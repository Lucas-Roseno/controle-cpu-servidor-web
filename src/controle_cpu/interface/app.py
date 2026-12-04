"""Simulador gráfico animado — controle da utilização de CPU (Tema 4).

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.interface                 # PI, cenário nominal
    .venv/bin/python -m controle_cpu.interface --controlador pid
    .venv/bin/python -m controle_cpu.interface --cenario saturacao
    .venv/bin/python -m controle_cpu.interface --sem-antiwindup --cenario saturacao
    .venv/bin/python -m controle_cpu.interface --salvar simulacao.mp4   # vídeo, sem abrir janela
    .venv/bin/python -m controle_cpu.interface --quadro 60 --salvar quadro.png

Teclas durante a simulação: espaço pausa/continua · R reinicia · + / − muda a
velocidade · C alterna PI/PID · A liga/desliga o anti-windup · 1, 2, 3 trocam
o cenário (nominal, saturação no máximo, saturação no mínimo).

A animação é guiada pelo simulador em Python: a cada quadro, o simulador
avança em tempo real (multiplicado pela velocidade) e todos os elementos são
redesenhados a partir do estado calculado.
"""

from __future__ import annotations

import argparse
import math
import os
import signal
import sys
import time
from pathlib import Path

# No Linux, o tema GTK do Qt aborta em algumas versões do GNOME (chave 'antialiasing' removida do
# esquema xsettings). O tema genérico evita o problema; uma escolha explícita do usuário é mantida.
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_QPA_PLATFORMTHEME", "generic")

import matplotlib
import numpy as np
from matplotlib.collections import LineCollection, PolyCollection

from ..model import ModelParameters
from .cenarios import CENARIOS, CONTROLADORES, Cenario, Controlador
from .requisitos import AGUARDANDO, ATENDE, AVALIANDO, NAO_ATENDE, avaliar
from .simulador import SimuladorTempoReal

BLUE, ORANGE, GREEN, RED = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
INK, INK_2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8986", "#d9d8d4"
SKY, PANEL = "#eef4fb", "#ffffff"
STATUS_STYLE = {
    ATENDE: ("#e6f4ea", "#0a7d3b", "✓ ATENDE"),
    NAO_ATENDE: ("#fdecec", "#b42318", "✗ NÃO ATENDE"),
    AVALIANDO: ("#fff6df", "#9a6700", "em avaliação"),
    AGUARDANDO: ("#f2f2f0", MUTED, "aguardando"),
}
N_REQ = 16          # círculos de requisições no fluxo
JANELA_CPU_S = 60.0  # janela do gráfico de CPU, como no Gerenciador de Tarefas
TM_LINHA, TM_GRADE = "#117dbb", "#d9eaf4"   # cores do gráfico de CPU do Gerenciador de Tarefas
TECLAS = "Espaço: pausa · R: reinicia · +/−: velocidade · C: PI/PID · A: anti-windup · 1/2/3: cenário"


def br(x: float, nd: int = 1) -> str:
    if abs(x) < 0.5 * 10**-nd:
        x = 0.0                     # evita "−0,00"
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


def _num(x: float) -> str:
    """Número em notação brasileira, sem zeros decimais supérfluos."""
    return br(x, 0) if abs(x - round(x)) < 1e-9 else br(x, 2).rstrip("0")


class Interface:
    def __init__(self, cenario: Cenario, controlador: Controlador, anti_windup: bool = True,
                 velocidade: float = 2.0):
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

        self.plt, self.Circle, self.FancyArrowPatch = plt, Circle, FancyArrowPatch
        self.FancyBboxPatch, self.Rectangle = FancyBboxPatch, Rectangle
        self.velocidade = velocidade
        self.pausado = False
        self.fig = plt.figure(figsize=(16, 9), dpi=100, facecolor="white")
        self.fig.canvas.manager.set_window_title("Simulador — Controle da utilização de CPU (Tema 4)") \
            if getattr(self.fig.canvas, "manager", None) else None
        self._configurar(cenario, controlador, anti_windup)

    # ------------------------------------------------------------------ montagem
    def _configurar(self, cenario: Cenario, controlador: Controlador, anti_windup: bool) -> None:
        self.cenario, self.controlador, self.anti_windup = cenario, controlador, anti_windup
        self.sim = SimuladorTempoReal(cenario, controlador, anti_windup)
        self.p: ModelParameters = self.sim.parametros
        self.fig.clear()
        self._fase = 0.0
        self._t_alvo = 0.0           # tempo simulado desejado (acumula frações de passo)
        self._ultimo_relogio = None
        self._montar()
        self.atualizar()

    def _caixa(self, ax, x0, y0, x1, y1, fc=PANEL, ec=MUTED, lw=1.0, r=0.012, z=0):
        ax.add_patch(self.FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                                         transform=ax.transAxes, fc=fc, ec=ec, lw=lw, zorder=z))

    def _estilo_grafico(self, ax) -> None:
        ax.grid(alpha=0.6, color=GRID, lw=0.7)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(MUTED)
        ax.tick_params(colors=INK_2, labelsize=8.5)

    def _montar(self) -> None:
        fig, p, c = self.fig, self.p, self.cenario
        fundo = fig.add_axes([0, 0, 1, 1], zorder=-10)
        fundo.set_axis_off()
        fig.text(0.012, 0.965, "Simulador — Controle da utilização de CPU em um servidor web (Tema 4)",
                 fontsize=17, weight="bold", color=INK, va="center")
        self.txt_cenario = fundo.text(0.988, 0.965, "", fontsize=10.5, color=INK_2, ha="right", va="center",
                                      transform=fundo.transAxes)
        fig.text(0.5, 0.012, TECLAS, fontsize=9, color=MUTED, ha="center")
        self._caixa(fundo, 0.006, 0.505, 0.688, 0.94, fc=SKY, ec="#c9d8ea", lw=1.0, r=0.01)

        # 1. Variáveis de interesse e cronômetro.
        ax = fig.add_axes([0.012, 0.515, 0.205, 0.415])
        ax.set_axis_off()
        self._caixa(ax, 0, 0.285, 1, 1)
        # Rótulos fixos no fundo; só os valores são redesenhados a cada quadro (texto é o item mais caro).
        rotulos = ("t", "CPU medida", "referência r", "erro e = r − z", "carga extra d", "L desejado",
                   "L_s solicitado", "L_ef efetivo", "u = L_s − 300", "saturação")
        ax.text(0.05, 0.955, "\n".join(f"{r:<15} =" for r in rotulos), family="monospace", fontsize=9.6,
                color=INK, va="top", linespacing=1.55, transform=ax.transAxes)
        self.txt_vars = ax.text(0.555, 0.955, "", family="monospace", fontsize=9.6, color=INK, va="top",
                                linespacing=1.55, transform=ax.transAxes)
        self._caixa(ax, 0, 0, 1, 0.255)
        ax.text(0.05, 0.205, "Cronômetro da simulação", fontsize=9.5, weight="bold", color=INK,
                transform=ax.transAxes, va="center")
        self.txt_crono = ax.text(0.95, 0.205, "", fontsize=9.5, color=INK, ha="right", va="center",
                                 transform=ax.transAxes)
        ax.add_patch(self.Rectangle((0.05, 0.09), 0.9, 0.06, transform=ax.transAxes, fc="#ececea", ec=MUTED, lw=0.8))
        self.crono = self.Rectangle((0.05, 0.09), 0.0, 0.06, transform=ax.transAxes, fc=BLUE, ec="none")
        ax.add_patch(self.crono)
        xd = 0.05 + 0.9 * c.inicio_perturbacao_s / c.horizonte_s
        self.crono_tick, = ax.plot([xd, xd], [0.07, 0.17], color=RED, lw=2, transform=ax.transAxes)
        ax.text(xd, 0.035, f"{br(c.inicio_perturbacao_s, 0)} s: perturbação", fontsize=8, color=RED,
                ha="center", va="center", transform=ax.transAxes)

        # 3. Faixa de perturbação.
        ax = fig.add_axes([0.225, 0.865, 0.455, 0.065])
        ax.set_axis_off()
        self.banner = self.FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.08",
                                          transform=ax.transAxes, fc="#eef3ee", ec=GREEN, lw=1.4)
        ax.add_patch(self.banner)
        self.txt_banner = ax.text(0.5, 0.5, "", ha="center", va="center", fontsize=11.5, weight="bold",
                                  transform=ax.transAxes)

        # 2. Representação do sistema (coordenadas de dados 0–100 × 0–60).
        ax = fig.add_axes([0.225, 0.515, 0.455, 0.34])
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 60)
        ax.set_axis_off()
        self.ax_sis = ax
        for (x, y) in ((5.5, 38), (8.5, 26), (4.0, 14)):
            ax.add_patch(self.Circle((x, y + 4.2), 1.8, color=INK_2, zorder=3))
            ax.add_patch(self.FancyBboxPatch((x - 2.6, y - 2.5), 5.2, 4.6, boxstyle="round,pad=0,rounding_size=1.6",
                                             color=INK_2, zorder=3))
        ax.text(6, 51, "Usuários", fontsize=10, color=INK_2, ha="center")
        ax.plot([12, 37], [26, 26], color=MUTED, lw=1.5, ls="--", zorder=1)
        ax.add_patch(self.FancyArrowPatch((35.5, 26), (38.5, 26), arrowstyle="-|>", mutation_scale=14,
                                          color=INK_2, lw=1.4))
        ax.text(24.5, 17, "requisições HTTP", fontsize=9, color=INK_2, ha="center")
        self.leg_req = ax.text(25, 12.5, "", fontsize=8.2, color=INK_2, ha="center", va="top", linespacing=1.4)
        self.req = [self.Circle((12, 26), 0.9, color=BLUE, zorder=4) for _ in range(N_REQ)]
        for circ in self.req:
            ax.add_patch(circ)

        # Admissão (variável manipulada).
        self.adm_box = self.FancyBboxPatch((39, 4), 19.5, 51, boxstyle="round,pad=0,rounding_size=1.2",
                                           fc=PANEL, ec=INK_2, lw=1.3)
        ax.add_patch(self.adm_box)
        self.adm_alerta = self.FancyBboxPatch((39, 4), 19.5, 51, boxstyle="round,pad=0,rounding_size=1.2",
                                              fill=False, ec=RED, lw=2.6, visible=False)
        ax.add_patch(self.adm_alerta)
        ax.text(48.75, 50.5, "Admissão", fontsize=11, weight="bold", color=INK, ha="center")
        ax.text(48.75, 46.5, "limite de concorrência", fontsize=8.5, color=INK_2, ha="center")
        self._g0, self._g1 = 40.5, 57.0          # faixa horizontal do medidor: 0 a 1.300 requisições
        gx = lambda L: self._g0 + (self._g1 - self._g0) * L / 1300.0
        self._gx = gx
        ax.add_patch(self.Rectangle((gx(0), 31), gx(1300) - gx(0), 4.5, fc="#ececea", ec=MUTED, lw=0.8))
        for L in (300, 1200):
            ax.plot([gx(L), gx(L)], [29.5, 37], color=INK, lw=1.6)
            ax.text(gx(L), 27.0, f"{L}", fontsize=7.5, color=INK_2, ha="center")
        self.gauge = self.Rectangle((gx(0), 31), 0, 4.5, fc=GREEN, ec="none")
        ax.add_patch(self.gauge)
        self.mk_ls, = ax.plot([], [], marker="v", ms=11, color=ORANGE, ls="none", zorder=5)
        self.mk_des, = ax.plot([], [], marker="v", ms=9, mfc="none", mec=INK_2, ls="none", zorder=5)
        self.txt_ls = ax.text(48.75, 19.5, "", fontsize=10, color=ORANGE, ha="center", weight="bold")
        self.txt_lef = ax.text(48.75, 14.5, "", fontsize=10, color=GREEN, ha="center", weight="bold")
        self.txt_sat = ax.text(48.75, 9.0, "", fontsize=8.8, ha="center", va="center", weight="bold", linespacing=1.3)
        ax.add_patch(self.FancyArrowPatch((59, 26), (63.5, 26), arrowstyle="-|>", mutation_scale=16,
                                          color=INK_2, lw=1.6))

        # CPU no estilo do Gerenciador de Tarefas: últimos 60 s rolando da direita para a esquerda.
        ax.add_patch(self.FancyBboxPatch((64.5, 2), 35, 55, boxstyle="round,pad=0,rounding_size=1.2",
                                         fc=PANEL, ec=MUTED, lw=1.0))
        ax.text(66, 52.3, "CPU", fontsize=13, weight="bold", color=INK)
        self.txt_cpu = ax.text(98.5, 52.3, "", fontsize=17, weight="bold", color=TM_LINHA, ha="right")
        ax.text(66, 46.8, "% de utilização", fontsize=8, color=INK_2)
        ax.text(98.5, 46.8, "100%", fontsize=8, color=INK_2, ha="right")
        ax.text(66, 4.3, "60 segundos", fontsize=8, color=INK_2)
        ax.text(98.5, 4.3, "0", fontsize=8, color=INK_2, ha="right")
        bx = self.fig.add_axes([0.225 + 0.455 * 0.66, 0.515 + 0.34 * 0.135, 0.455 * 0.325, 0.34 * 0.625])
        bx.set_xlim(-JANELA_CPU_S, 0)
        bx.set_ylim(0, 100)
        bx.set_xticks([])
        bx.set_yticks([])
        bx.set_facecolor("white")
        for sp in bx.spines.values():
            sp.set_color(TM_LINHA)
            sp.set_linewidth(1.0)
        for y in range(10, 100, 10):
            bx.axhline(y, color=TM_GRADE, lw=0.8, zorder=0)
        # Linhas verticais da grade andam com o tempo, como no gerenciador.
        self.tm_grade = LineCollection([], colors=TM_GRADE, linewidths=0.8, zorder=0)
        bx.add_collection(self.tm_grade)
        self.tm_area = PolyCollection([], facecolors=TM_LINHA, alpha=0.13, edgecolors="none", zorder=1)
        bx.add_collection(self.tm_area)
        self.tm_linha, = bx.plot([], [], color=TM_LINHA, lw=1.3, zorder=2)

        # 4. Equação do controlador (imagem estática com os valores).
        ax = fig.add_axes([0.695, 0.505, 0.298, 0.435])
        ax.set_axis_off()
        self._caixa(ax, 0, 0, 1, 1, ec=INK_2, lw=1.2)
        k = self.controlador
        ax.text(0.05, 0.92, f"Controlador {k.nome} (ganhos fixos do projeto)", fontsize=12, weight="bold", color=INK,
                transform=ax.transAxes, va="center")
        ax.text(0.5, 0.70, r"$C(s) = K_P + \dfrac{K_I}{s} + K_D\,s$", fontsize=24, color=INK, ha="center",
                va="center", transform=ax.transAxes)
        kd = "0" if k.kd == 0 else _num(k.kd).replace(",", "{,}")
        eq = (rf"$C(s) = {_num(k.kp).replace(',', '{,}')} + \dfrac{{{_num(k.ki).replace(',', '{,}')}}}{{s}}"
              rf" + {kd}\,s$")
        ax.text(0.5, 0.45, eq, fontsize=24, color=BLUE, ha="center", va="center", transform=ax.transAxes)
        unid = f"K_P = {_num(k.kp)} req/pp   ·   K_I = {_num(k.ki)} req/(pp·s)   ·   K_D = {_num(k.kd)} req·s/pp"
        ax.text(0.5, 0.25, unid, fontsize=9.5, color=INK_2, ha="center", transform=ax.transAxes)
        notas = ["Implementação discreta: Ts = 0,1 s, limite saturado em [300, 1.200] e inteiro"]
        if k.tf:
            notas.append(f"Derivada filtrada: K_D·s/(T_f·s + 1), T_f = {_num(k.tf)} s")
        notas.append("Anti-windup: integração condicional" if self.anti_windup else
                     "Anti-windup DESLIGADO (demonstração de windup)")
        for i, nota in enumerate(notas):
            ax.text(0.5, 0.155 - 0.055 * i, nota, fontsize=8.6, ha="center", transform=ax.transAxes,
                    color=RED if "DESLIGADO" in nota else INK_2)

        # 5. Variável controlada.
        ax = fig.add_axes([0.045, 0.085, 0.29, 0.355])
        self._estilo_grafico(ax)
        ax.set_xlim(0, c.horizonte_s)
        ax.set_ylim(35, max(80, c.referencia_pct + c.perturbacao_pp + 4))
        ax.axhspan(c.referencia_pct - 0.02 * (c.referencia_pct - 40), c.referencia_pct + 0.02 * (c.referencia_pct - 40),
                   color="#e9e9e6", zorder=0)
        ax.axhline(c.referencia_pct, color=INK_2, ls=":", lw=1.6, label=f"Referência {br(c.referencia_pct, 0)}% (faixa ± 2%)")
        ax.axvline(c.inicio_perturbacao_s, color=RED, ls="--", lw=1.1)
        ax.text(c.inicio_perturbacao_s - 0.8, ax.get_ylim()[1] - 3, f"perturbação +{br(c.perturbacao_pp, 0)} pp",
                color=RED, fontsize=8.5, ha="right")
        self.ln_cpu, = ax.plot([], [], color=BLUE, lw=2.2, label="CPU medida (%)")
        self.cur_cpu = ax.axvline(0, color=INK, lw=1.1)
        ax.set_title("Variável controlada: utilização da CPU", fontsize=11.5, color=INK, loc="left")
        ax.set_xlabel("Tempo (s)", color=INK_2)
        ax.set_ylabel("Utilização da CPU (%)", color=INK_2)
        ax.legend(loc="lower right", fontsize=8.5, frameon=False)

        # 6. Variável manipulada, com zonas de saturação.
        ax = fig.add_axes([0.385, 0.085, 0.3, 0.355])
        self._estilo_grafico(ax)
        ax.set_xlim(0, c.horizonte_s)
        ax.set_ylim(0, 1900)
        for lo, hi in ((p.max_limit_requests, 1900), (0, p.min_limit_requests)):
            ax.axhspan(lo, hi, fc="#fbe3e3", ec="#f0a8a8", hatch="//", lw=0, zorder=0)
        ax.axhline(p.max_limit_requests, color=INK_2, ls=":", lw=1.3)
        ax.axhline(p.min_limit_requests, color=INK_2, ls=":", lw=1.3)
        ax.text(89, 1240, "zona de saturação (L > 1.200)", fontsize=8, color=RED, ha="right")
        ax.text(89, 120, "zona de saturação (L < 300)", fontsize=8, color=RED, ha="right")
        ax.axvline(c.inicio_perturbacao_s, color=RED, ls="--", lw=1.1)
        self.ln_des, = ax.plot([], [], color=INK_2, lw=1.3, ls="--", label="L desejado pelo controlador (antes da saturação)")
        self.ln_ls, = ax.plot([], [], color=ORANGE, lw=2.2, label="L_s solicitado (saturado e inteiro)")
        self.ln_lef, = ax.plot([], [], color=GREEN, lw=2.0, label="L_ef efetivo (após admissão)")
        self.sc_sat = ax.scatter([], [], s=10, color=RED, zorder=5, label="instantes em saturação")
        self.cur_l = ax.axvline(0, color=INK, lw=1.1)
        ax.set_title("Variável manipulada: limite de concorrência", fontsize=11.5, color=INK, loc="left")
        ax.set_xlabel("Tempo (s)", color=INK_2)
        ax.set_ylabel("Requisições concorrentes", color=INK_2)
        ax.legend(loc="upper center", ncol=2, fontsize=7.4, frameon=True, framealpha=0.95, edgecolor=GRID,
                  columnspacing=1.0, handlelength=1.8)

        # 7. Requisitos.
        ax = fig.add_axes([0.695, 0.04, 0.298, 0.445])
        ax.set_axis_off()
        self._caixa(ax, 0, 0, 1, 1, ec=INK_2, lw=1.2)
        ax.text(0.04, 0.935, "Requisitos (avaliados durante a simulação)", fontsize=12, weight="bold", color=INK,
                transform=ax.transAxes, va="center")
        for x, h in ((0.04, "Requisito"), (0.47, "Meta"), (0.595, "Medido"), (0.80, "Status")):
            ax.text(x, 0.845, h, fontsize=9.5, weight="bold", color=INK_2, transform=ax.transAxes, va="center")
        ax.plot([0.03, 0.97], [0.81, 0.81], color=GRID, lw=1, transform=ax.transAxes)
        self.req_rows = []
        for i in range(5):
            y = 0.725 - i * 0.135
            nome = ax.text(0.04, y, "", fontsize=9.6, color=INK, transform=ax.transAxes, va="center")
            meta = ax.text(0.47, y, "", fontsize=9.6, color=INK, transform=ax.transAxes, va="center")
            val = ax.text(0.595, y, "", fontsize=9.6, color=INK, transform=ax.transAxes, va="center")
            caixa = self.FancyBboxPatch((0.755, y - 0.042), 0.225, 0.084, boxstyle="round,pad=0,rounding_size=0.015",
                                        transform=ax.transAxes, lw=1.2)
            ax.add_patch(caixa)
            st = ax.text(0.8675, y, "", fontsize=8.2, weight="bold", ha="center", transform=ax.transAxes, va="center")
            self.req_rows.append((nome, meta, val, caixa, st))
        # Redesenhados a cada quadro (blitting). Os demais elementos que mudam (faixa de perturbação,
        # selos dos requisitos, cabeçalho) só mudam em eventos: quando a
        # assinatura deles muda, o fundo inteiro é redesenhado uma vez.
        self.dinamicos = [
            self.txt_vars, self.txt_crono, self.crono, self.crono_tick, *self.req, self.gauge, self.mk_ls,
            self.mk_des, self.txt_ls, self.txt_lef, self.txt_sat, self.adm_alerta, self.txt_cpu, self.tm_grade, self.tm_area, self.tm_linha,
            self.ln_cpu, self.cur_cpu, self.ln_des, self.ln_ls, self.ln_lef, self.sc_sat, self.cur_l,
            *[row[2] for row in self.req_rows],
        ]
        self._assinatura = None
        self.txt_req_nota = ax.text(0.04, 0.03, "Subida, acomodação, sobressinal e erro: janela [0, 45) s. Recuperação: voltar\n"
                                    "à faixa ±2% da referência em até 18 s após t = 45 s (meta adotada pelo grupo).",
                                    fontsize=7.6, color=MUTED, transform=ax.transAxes, linespacing=1.3)

    # ------------------------------------------------------------------ atualização
    def atualizar(self) -> None:
        sim, c, p = self.sim, self.cenario, self.p
        if sim.k == 0:
            sim.passo()
        e = sim.ultimo
        n = sim.k
        t, cpu = sim.t[:n], sim.cpu[:n]
        sat_txt = {"não": "não", "máximo": "SIM (máximo 1.200)", "mínimo": "SIM (mínimo 300)"}[e.saturado]
        self.txt_vars.set_text(
            f"{br(e.t, 1):>7} s\n"
            f"{br(e.cpu_pct, 1):>7} %\n"
            f"{br(e.referencia_pct, 1):>7} %\n"
            f"{br(e.erro_pp, 2):>7} pp\n"
            f"{'+' + br(e.perturbacao_pp, 1):>7} pp\n"
            f"{br(e.limite_desejado, 0):>7} req\n"
            f"{br(e.limite_solicitado, 0):>7} req\n"
            f"{br(e.limite_efetivo, 0):>7} req\n"
            f"{br(e.limite_solicitado - 300, 0):>7} req\n"
            f"{sat_txt:>7}")
        self.txt_crono.set_text(f"{br(e.t, 1)} / {br(c.horizonte_s, 1)} s" + ("  (pausado)" if self.pausado else ""))
        self.crono.set_width(0.9 * min(1.0, e.t / c.horizonte_s))
        vel = f"velocidade {br(self.velocidade, 1)}×" + (" · pausado" if self.pausado else "")
        self.txt_cenario.set_text(f"{c.titulo} · {self.controlador.nome} · {vel}")

        # Perturbação.
        ativa = e.perturbacao_pp != 0
        if ativa:
            self.banner.set(fc="#fdecec", ec=RED)
            self.txt_banner.set(text=f"⚠ PERTURBAÇÃO ATIVA desde t = {br(c.inicio_perturbacao_s, 0)} s: "
                                     f"carga por requisição +{br(c.perturbacao_pp, 0)} pp de CPU", color=RED)
        else:
            self.banner.set(fc="#eef3ee", ec=GREEN)
            self.txt_banner.set(text=f"Sem perturbação · carga extra de +{br(c.perturbacao_pp, 0)} pp prevista "
                                     f"para t = {br(c.inicio_perturbacao_s, 0)} s", color="#0a7d3b")

        # Fluxo de requisições: a velocidade acompanha o limite efetivo.
        frac_pesadas = min(0.75, abs(e.perturbacao_pp) / 24) if ativa else 0.0
        for i, circ in enumerate(self.req):
            s = (self._fase + i / N_REQ) % 1.0
            pesada = ativa and ((i * 0.618) % 1.0) < frac_pesadas
            circ.center = (12 + 24 * s, 26 + 1.2 * math.sin(2 * math.pi * (s * 2 + i * 0.3)))
            circ.set(radius=1.35 if pesada else 0.85, color=RED if pesada else BLUE)
        self.leg_req.set_text("velocidade do fluxo ∝ L_ef" + ("\n● vermelho: requisição pesada" if ativa else ""))

        # Admissão.
        gx = self._gx
        self.gauge.set_width(gx(max(0.0, e.limite_efetivo)) - gx(0))
        self.mk_ls.set_data([gx(e.limite_solicitado)], [38.5])
        if e.saturado != "não":
            self.mk_des.set_data([gx(min(1300, max(0, e.limite_desejado)))], [38.5])
            self.adm_alerta.set_visible(True)
            self.txt_sat.set(text=f"SATURADO\ndesejado: {br(e.limite_desejado, 0)}", color=RED)
        else:
            self.mk_des.set_data([], [])
            self.adm_alerta.set_visible(False)
            self.txt_sat.set(text="sem saturação", color="#0a7d3b")
        self.txt_ls.set_text(f"▼ L_s = {br(e.limite_solicitado, 0)}")
        self.txt_lef.set_text(f"L_ef = {br(e.limite_efetivo, 0)}")

        # CPU no estilo do Gerenciador de Tarefas: eixo x = segundos atrás (de −60 a 0).
        self.txt_cpu.set_text(f"{br(e.cpu_pct, 0)}%")
        recente = t >= e.t - JANELA_CPU_S
        x, y = t[recente] - e.t, cpu[recente]
        self.tm_linha.set_data(x, y)
        self.tm_area.set_verts([np.column_stack([np.r_[x[0], x, x[-1]], np.r_[0.0, y, 0.0]])] if x.size > 1 else [])
        passo = JANELA_CPU_S / 10
        marcas = np.arange(math.ceil((e.t - JANELA_CPU_S) / passo), math.floor(e.t / passo) + 1) * passo - e.t
        self.tm_grade.set_segments([[(m, 0), (m, 100)] for m in marcas if -JANELA_CPU_S < m < 0])

        # Gráficos.
        self.ln_cpu.set_data(t, cpu)
        self.cur_cpu.set_xdata([e.t, e.t])
        self.ln_des.set_data(t, np.clip(sim.desejado[:n], -50, 1640))
        self.ln_ls.set_data(t, sim.solicitado[:n])
        self.ln_lef.set_data(t, sim.efetivo[:n])
        sat = (sim.desejado[:n] > p.max_limit_requests + 1e-9) | (sim.desejado[:n] < p.min_limit_requests - 1e-9)
        self.sc_sat.set_offsets(np.column_stack([t[sat], sim.solicitado[:n][sat]]) if sat.any() else np.empty((0, 2)))
        self.cur_l.set_xdata([e.t, e.t])

        # Requisitos.
        requisitos = avaliar(sim)
        self._assinatura_nova = (self.txt_cenario.get_text(), ativa, tuple(r.status for r in requisitos))
        for (nome, meta, val, caixa, st), req in zip(self.req_rows, requisitos):
            fc, cor, rotulo = STATUS_STYLE[req.status]
            if not nome.get_text():
                nome.set_text(req.nome)
                meta.set_text(req.meta)
            val.set_text(req.valor)
            caixa.set(fc=fc, ec=cor)
            st.set(text=rotulo, color=cor)

    def avancar(self, dt_sim: float) -> None:
        """Avança o simulador ``dt_sim`` segundos e a fase da animação do fluxo."""
        if self.sim.terminou:
            return
        self._t_alvo += dt_sim
        self.sim.avancar_ate(self._t_alvo)
        e = self.sim.ultimo
        taxa = 0.12 + 0.55 * max(0.0, e.limite_efetivo - 300) / 900
        self._fase = (self._fase + taxa * dt_sim) % 1.0

    # ------------------------------------------------------------------ modo interativo
    def _quadro(self, _):
        agora = time.perf_counter()
        if self._ultimo_relogio is not None and not self.pausado:
            self.avancar(min(0.25, agora - self._ultimo_relogio) * self.velocidade)
        self._ultimo_relogio = agora
        self.atualizar()
        if self._assinatura_nova != self._assinatura:
            # Um elemento do fundo mudou: redesenha tudo uma vez e recomeça o cache do blitting.
            self._assinatura = self._assinatura_nova
            anim = getattr(self, "_anim", None)
            if anim is not None:
                anim._blit_cache.clear()
            self.fig.canvas.draw()
        return self.dinamicos

    def _tecla(self, ev) -> None:
        k = (ev.key or "").lower()
        if k == " ":
            self.pausado = not self.pausado
        elif k in ("+", "="):
            self.velocidade = min(16.0, self.velocidade * 2)
        elif k in ("-", "_"):
            self.velocidade = max(0.25, self.velocidade / 2)
        elif k in ("r", "c", "a", "1", "2", "3"):
            cenario, controlador, aw = self.cenario, self.controlador, self.anti_windup
            if k == "c":
                controlador = CONTROLADORES["pid" if controlador.nome == "PI" else "pi"]
            elif k == "a":
                aw = not aw
            elif k in ("1", "2", "3"):
                cenario = list(CENARIOS.values())[int(k) - 1]
            self._anim.event_source.stop()
            self._configurar(cenario, controlador, aw)
            self._iniciar_animacao()

    def executar(self) -> None:
        interrompido = False

        def solicitar_encerramento(_sinal, _quadro) -> None:
            nonlocal interrompido
            interrompido = True

        def encerrar_se_solicitado() -> bool:
            if not interrompido:
                return True
            fonte = self._anim.event_source
            if fonte is not None:
                fonte.stop()
            self.plt.close(self.fig)
            return False

        # O handler de SIGINT pode ser chamado durante um desenho do Tkinter.
        # Fechar a janela pelo timer evita interromper esse callback com uma exceção.
        timer_encerramento = self.fig.canvas.new_timer(interval=50)
        timer_encerramento.add_callback(encerrar_se_solicitado)
        sinal_anterior = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, solicitar_encerramento)
        self.fig.canvas.mpl_connect("key_press_event", self._tecla)
        try:
            self._iniciar_animacao()
            timer_encerramento.start()
            self.plt.show()
        finally:
            timer_encerramento.stop()
            animacao = getattr(self, "_anim", None)
            if animacao is not None and animacao.event_source is not None:
                animacao.event_source.stop()
            self.plt.close(self.fig)
            signal.signal(signal.SIGINT, sinal_anterior)

    def _iniciar_animacao(self) -> None:
        """Blitting: o fundo estático é desenhado uma vez; por quadro, só os elementos dinâmicos."""
        from matplotlib.animation import FuncAnimation

        for artista in self.dinamicos:
            artista.set_animated(True)
        self._ultimo_relogio = None
        self._anim = FuncAnimation(self.fig, self._quadro, interval=15, blit=True, cache_frame_data=False)
        self.fig.canvas.draw_idle()

    # ------------------------------------------------------------------ exportação
    def salvar_video(self, caminho: Path, fps: int = 20) -> None:
        from matplotlib.animation import FFMpegWriter, PillowWriter

        writer = FFMpegWriter(fps=fps, bitrate=3000) if caminho.suffix == ".mp4" else PillowWriter(fps=fps)
        passo = self.velocidade / fps
        with writer.saving(self.fig, str(caminho), dpi=100):
            while True:
                self.atualizar()
                writer.grab_frame()
                if self.sim.terminou:
                    break
                self.avancar(passo)

    def salvar_quadro(self, t_alvo: float, caminho: Path) -> None:
        while not self.sim.terminou and self._t_alvo < t_alvo - 1e-9:
            self.avancar(min(0.5, t_alvo - self._t_alvo))
        self.atualizar()
        self.fig.savefig(caminho, dpi=100, facecolor="white")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Simulador gráfico do controle de CPU (Tema 4)")
    parser.add_argument("--controlador", choices=sorted(CONTROLADORES), default="pi")
    parser.add_argument("--cenario", choices=list(CENARIOS), default="nominal")
    parser.add_argument("--sem-antiwindup", action="store_true", help="desliga a integração condicional")
    parser.add_argument("--velocidade", type=float, default=2.0, help="tempo simulado por segundo real")
    parser.add_argument("--salvar", type=Path, help="grava .mp4/.gif (animação) ou .png (com --quadro)")
    parser.add_argument("--quadro", type=float, help="instante, em s, do quadro salvo em PNG")
    args = parser.parse_args(argv)

    if args.salvar:
        matplotlib.use("Agg")
    app = Interface(CENARIOS[args.cenario], CONTROLADORES[args.controlador], not args.sem_antiwindup,
                    args.velocidade)
    if args.salvar and args.quadro is not None:
        app.salvar_quadro(args.quadro, args.salvar)
    elif args.salvar:
        app.salvar_video(args.salvar)
    else:
        if matplotlib.get_backend().lower() == "agg":
            sys.exit("Nenhum backend gráfico disponível. Instale tkinter ou PyQt6 (pip install -e '.[interface]').")
        app.executar()
    print(f"Gerado: {args.salvar}" if args.salvar else "", end="")


if __name__ == "__main__":
    main()
