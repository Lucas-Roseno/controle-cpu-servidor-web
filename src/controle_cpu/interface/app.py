"""Simulador gráfico animado — controle da utilização de CPU (Tema 4).

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.interface                 # PI, cenário nominal
    .venv/bin/python -m controle_cpu.interface --controlador pid
    .venv/bin/python -m controle_cpu.interface --cenario saturacao
    .venv/bin/python -m controle_cpu.interface --sem-antiwindup --cenario saturacao
    .venv/bin/python -m controle_cpu.interface --salvar simulacao.mp4   # vídeo, sem abrir janela
    .venv/bin/python -m controle_cpu.interface --quadro 60 --salvar quadro.png

A banda inferior da janela traz controles interativos (botões e sliders) para
reprodução, cenário, controlador, anti-windup, referência, perturbação,
velocidade e ganhos. As teclas continuam funcionando: espaço pausa/continua,
R reinicia, +/− muda a velocidade, C alterna PI/PID, A liga/desliga o
anti-windup, 1/2/3 trocam o cenário.
"""

from __future__ import annotations

import argparse
import math
import os
import signal
import sys
import time
from dataclasses import replace
from pathlib import Path

# No Linux, o tema GTK do Qt aborta em algumas versões do GNOME. O tema genérico evita o problema.
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_QPA_PLATFORMTHEME", "generic")

import matplotlib
import numpy as np
from matplotlib.collections import LineCollection, PolyCollection

from ..controllers.pi import DiscretePI, PIGains
from ..controllers.pid import DiscretePID, PIDGains
from ..model import ModelParameters
from .cenarios import CENARIOS, CONTROLADORES, Cenario, Controlador
from .requisitos import AGUARDANDO, ATENDE, AVALIANDO, NAO_ATENDE, avaliar
from .simulador import SimuladorTempoReal

BLUE, ORANGE, GREEN, RED = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
INK, INK_2, MUTED, GRID = "#0b0b0b", "#52514e", "#5c5b58", "#d9d8d4"
SKY, PANEL = "#eef4fb", "#ffffff"
STATUS_STYLE = {
    ATENDE: ("#e6f4ea", "#0a7d3b", "✓ ATENDE"),
    NAO_ATENDE: ("#fdecec", "#b42318", "FALHOU"),
    AVALIANDO: ("#fff6df", "#9a6700", "avaliando"),
    AGUARDANDO: ("#f2f2f0", MUTED, "aguardando"),
}
N_REQ = 16
JANELA_CPU_S = 60.0
TM_LINHA, TM_GRADE = "#117dbb", "#d9eaf4"
TF_PADRAO = 1.25


def _pi_factory(kp, ki):
    def make(aw):
        return DiscretePI(PIGains(kp=float(kp), ki=float(ki)), "condicional" if aw else "nenhum")
    return make


def _pid_factory(kp, ki, kd, tf):
    def make(aw):
        return DiscretePID(PIDGains(kp=float(kp), ki=float(ki), kd=float(kd), tf=float(tf)),
                           "conditional" if aw else "none")
    return make


def _construir_controlador(nome: str, kp: float, ki: float, kd: float = 0.0,
                            tf: float = TF_PADRAO) -> Controlador:
    """Constrói um Controlador com ganhos arbitrários (usado pelos sliders)."""
    if nome.upper() == "PI":
        return Controlador("PI", float(kp), float(ki), 0.0, None, _pi_factory(kp, ki))
    return Controlador("PID", float(kp), float(ki), float(kd), float(tf),
                       _pid_factory(kp, ki, kd, tf))


def br(x: float, nd: int = 1) -> str:
    if abs(x) < 0.5 * 10**-nd:
        x = 0.0
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


def _num(x: float) -> str:
    """Número em notação brasileira, sem zeros decimais supérfluos."""
    return br(x, 0) if abs(x - round(x)) < 1e-9 else br(x, 2).rstrip("0")


class Interface:
    def __init__(self, cenario: Cenario, controlador: Controlador, anti_windup: bool = True,
                 velocidade: float = 2.0):
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

        self.plt = plt
        self.Circle, self.FancyArrowPatch = Circle, FancyArrowPatch
        self.FancyBboxPatch, self.Rectangle = FancyBboxPatch, Rectangle
        self.velocidade = velocidade
        self.pausado = False
        self._slider_atualizando = False
        self._montado = False
        self._widgets: list = []       # referências para evitar garbage collection
        self.cenario = cenario
        self.controlador = controlador
        self.anti_windup = anti_windup
        self.fig = plt.figure(figsize=(16, 9), dpi=110, facecolor="white")
        if getattr(self.fig.canvas, "manager", None):
            self.fig.canvas.manager.set_window_title("Simulador — Controle da utilização de CPU (Tema 4)")
        self._configurar(cenario, controlador, anti_windup)

    # ------------------------------------------------------------------ configuração
    def _configurar(self, cenario: Cenario, controlador: Controlador, anti_windup: bool) -> None:
        self.cenario, self.controlador, self.anti_windup = cenario, controlador, anti_windup
        self.sim = SimuladorTempoReal(cenario, controlador, anti_windup)
        self.p: ModelParameters = self.sim.parametros
        self._fase = 0.0
        self._t_alvo = 0.0
        self._ultimo_relogio = None
        if not self._montado:
            self._montar()
            self._montar_controles()
            self._montado = True
        else:
            self._atualizar_estatico()
        self.atualizar()
        self.fig.canvas.draw_idle() if self._montado else None

    def _caixa(self, ax, x0, y0, x1, y1, fc=PANEL, ec=MUTED, lw=1.0, r=0.012, z=0):
        ax.add_patch(self.FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                                         transform=ax.transAxes, fc=fc, ec=ec, lw=lw, zorder=z))

    def _estilo_grafico(self, ax) -> None:
        ax.grid(alpha=0.6, color=GRID, lw=0.7)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(MUTED)
        ax.tick_params(colors=INK_2, labelsize=12)

    # ------------------------------------------------------------------ montagem
    def _montar(self) -> None:
        fig, p, c = self.fig, self.p, self.cenario
        fundo = fig.add_axes([0, 0, 1, 1], zorder=-10)
        fundo.set_axis_off()
        self._fundo = fundo
        fig.text(0.012, 0.975, "Simulador — Controle da utilização de CPU em um servidor web (Tema 4)",
                 fontsize=17, weight="bold", color=INK, va="center")
        self.txt_cenario = fundo.text(0.988, 0.975, "", fontsize=12, color=INK_2, ha="right", va="center",
                                      transform=fundo.transAxes)
        self._caixa(fundo, 0.006, 0.595, 0.688, 0.955, fc=SKY, ec="#c9d8ea", lw=1.0, r=0.01)

        # 1. Variáveis de interesse e cronômetro.
        ax = fig.add_axes([0.012, 0.603, 0.205, 0.342])
        ax.set_axis_off()
        self._caixa(ax, 0, 0.285, 1, 1)
        rotulos = ("t", "CPU medida", "referência r", "erro e = r − z", "carga extra d", "L desejado",
                   "L_s solicitado", "L_ef efetivo", "u = L_s − 300", "saturação")
        ax.text(0.05, 0.955, "\n".join(f"{r:<15} =" for r in rotulos), family="monospace", fontsize=12,
                color=INK, va="top", linespacing=1.15, transform=ax.transAxes)
        self.txt_vars = ax.text(0.63, 0.955, "", family="monospace", fontsize=12, color=INK, va="top",
                                linespacing=1.15, transform=ax.transAxes)
        self._caixa(ax, 0, 0, 1, 0.255)
        ax.text(0.05, 0.205, "Tempo simulado", fontsize=12, weight="bold", color=INK,
                transform=ax.transAxes, va="center")
        self.txt_crono = ax.text(0.95, 0.205, "", fontsize=12, color=INK, ha="right", va="center",
                                 transform=ax.transAxes)
        ax.add_patch(self.Rectangle((0.05, 0.09), 0.9, 0.06, transform=ax.transAxes, fc="#ececea", ec=MUTED, lw=0.8))
        self.crono = self.Rectangle((0.05, 0.09), 0.0, 0.06, transform=ax.transAxes, fc=BLUE, ec="none")
        ax.add_patch(self.crono)
        xd = 0.05 + 0.9 * c.inicio_perturbacao_s / c.horizonte_s
        self.crono_tick, = ax.plot([xd, xd], [0.07, 0.17], color=RED, lw=2, transform=ax.transAxes)
        self._crono_tick_label = ax.text(xd, 0.035, f"{br(c.inicio_perturbacao_s, 0)} s: perturbação",
                                         fontsize=12, color=RED, ha="center", va="center", transform=ax.transAxes)

        # 3. Faixa de perturbação.
        ax = fig.add_axes([0.225, 0.895, 0.455, 0.052])
        ax.set_axis_off()
        self.banner = self.FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.08",
                                          transform=ax.transAxes, fc="#eef3ee", ec=GREEN, lw=1.4)
        ax.add_patch(self.banner)
        self.txt_banner = ax.text(0.5, 0.5, "", ha="center", va="center", fontsize=12, weight="bold",
                                  transform=ax.transAxes)

        # 2. Representação do sistema.
        ax = fig.add_axes([0.225, 0.603, 0.455, 0.284])
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 60)
        ax.set_axis_off()
        self.ax_sis = ax
        for (x, y) in ((5.5, 38), (8.5, 26), (4.0, 14)):
            ax.add_patch(self.Circle((x, y + 4.2), 1.8, color=INK_2, zorder=3))
            ax.add_patch(self.FancyBboxPatch((x - 2.6, y - 2.5), 5.2, 4.6, boxstyle="round,pad=0,rounding_size=1.6",
                                             color=INK_2, zorder=3))
        ax.text(6, 51, "Usuários", fontsize=12, color=INK_2, ha="center")
        ax.plot([12, 37], [26, 26], color=MUTED, lw=1.5, ls="--", zorder=1)
        ax.add_patch(self.FancyArrowPatch((35.5, 26), (38.5, 26), arrowstyle="-|>", mutation_scale=14,
                                          color=INK_2, lw=1.4))
        ax.text(24.5, 17, "requisições HTTP", fontsize=12, color=INK_2, ha="center")
        self.leg_req = ax.text(25, 12.5, "", fontsize=12, color=INK_2, ha="center", va="top", linespacing=1.4)
        self.req = [self.Circle((12, 26), 0.9, color=BLUE, zorder=4) for _ in range(N_REQ)]
        for circ in self.req:
            ax.add_patch(circ)

        self.adm_box = self.FancyBboxPatch((39, 4), 19.5, 51, boxstyle="round,pad=0,rounding_size=1.2",
                                           fc=PANEL, ec=INK_2, lw=1.3)
        ax.add_patch(self.adm_box)
        self.adm_alerta = self.FancyBboxPatch((39, 4), 19.5, 51, boxstyle="round,pad=0,rounding_size=1.2",
                                              fill=False, ec=RED, lw=2.6, visible=False)
        ax.add_patch(self.adm_alerta)
        ax.text(48.75, 50.5, "Admissão", fontsize=12, weight="bold", color=INK, ha="center")
        ax.text(48.75, 46.5, "limite (req.)", fontsize=12, color=INK_2, ha="center")
        self._g0, self._g1 = 40.5, 57.0
        gx = lambda L: self._g0 + (self._g1 - self._g0) * L / 1300.0
        self._gx = gx
        ax.add_patch(self.Rectangle((gx(0), 31), gx(1300) - gx(0), 4.5, fc="#ececea", ec=MUTED, lw=0.8))
        for L in (300, 1200):
            ax.plot([gx(L), gx(L)], [29.5, 37], color=INK, lw=1.6)
            ax.text(gx(L), 27.0, f"{L}", fontsize=12, color=INK_2, ha="center")
        self.gauge = self.Rectangle((gx(0), 31), 0, 4.5, fc=GREEN, ec="none")
        ax.add_patch(self.gauge)
        self.mk_ls, = ax.plot([], [], marker="v", ms=11, color=ORANGE, ls="none", zorder=5)
        self.mk_des, = ax.plot([], [], marker="v", ms=9, mfc="none", mec=INK_2, ls="none", zorder=5)
        self.txt_ls = ax.text(48.75, 19.5, "", fontsize=12, color=ORANGE, ha="center", weight="bold")
        self.txt_lef = ax.text(48.75, 14.5, "", fontsize=12, color=GREEN, ha="center", weight="bold")
        self.txt_sat = ax.text(48.75, 9.0, "", fontsize=12, ha="center", va="center", weight="bold", linespacing=1.3)
        ax.add_patch(self.FancyArrowPatch((59, 26), (63.5, 26), arrowstyle="-|>", mutation_scale=16,
                                          color=INK_2, lw=1.6))

        # CPU estilo Gerenciador de Tarefas.
        ax.add_patch(self.FancyBboxPatch((64.5, 2), 35, 55, boxstyle="round,pad=0,rounding_size=1.2",
                                         fc=PANEL, ec=MUTED, lw=1.0))
        ax.text(66, 52.3, "CPU", fontsize=13, weight="bold", color=INK)
        self.txt_cpu = ax.text(98.5, 52.3, "", fontsize=17, weight="bold", color=TM_LINHA, ha="right")
        ax.text(66, 46.8, "% de utilização", fontsize=12, color=INK_2)
        ax.text(98.5, 46.8, "100%", fontsize=12, color=INK_2, ha="right")
        ax.text(66, 4.3, "60 segundos", fontsize=12, color=INK_2)
        ax.text(98.5, 4.3, "0", fontsize=12, color=INK_2, ha="right")
        bx = self.fig.add_axes([0.225 + 0.455 * 0.66, 0.603 + 0.284 * 0.135, 0.455 * 0.325, 0.284 * 0.625])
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
        self.tm_grade = LineCollection([], colors=TM_GRADE, linewidths=0.8, zorder=0)
        bx.add_collection(self.tm_grade)
        self.tm_area = PolyCollection([], facecolors=TM_LINHA, alpha=0.13, edgecolors="none", zorder=1)
        bx.add_collection(self.tm_area)
        self.tm_linha, = bx.plot([], [], color=TM_LINHA, lw=1.3, zorder=2)

        # 4. Equação do controlador.
        ax = fig.add_axes([0.695, 0.595, 0.298, 0.355])
        ax.set_axis_off()
        self.ax_eq = ax
        self._caixa(ax, 0, 0, 1, 1, ec=INK_2, lw=1.2)
        self.eq_titulo = ax.text(0.05, 0.92, "", fontsize=12, weight="bold", color=INK,
                                 transform=ax.transAxes, va="center")
        ax.text(0.5, 0.70, r"$C(s) = K_P + \dfrac{K_I}{s} + K_D\,s$", fontsize=24, color=INK, ha="center",
                va="center", transform=ax.transAxes)
        self.eq_valores = ax.text(0.5, 0.45, "", fontsize=24, color=BLUE, ha="center", va="center",
                                  transform=ax.transAxes)
        self.eq_unidades = ax.text(0.5, 0.30, "", fontsize=12, color=INK_2, ha="center", va="top",
                                  linespacing=1.15, transform=ax.transAxes)
        self.eq_notas = [ax.text(0.5, 0.155 - 0.06 * i, "", fontsize=12, ha="center",
                                 transform=ax.transAxes) for i in range(3)]

        # 5. Variável controlada.
        ax = fig.add_axes([0.045, 0.32, 0.29, 0.24])
        self.ax_cpu = ax
        self._estilo_grafico(ax)
        ax.set_xlim(0, c.horizonte_s)
        self._ref_band = ax.axhspan(0, 0, color="#e9e9e6", zorder=0)
        self._ref_line = ax.axhline(0, color=INK_2, ls=":", lw=1.6)
        self._dist_vline_cpu = ax.axvline(c.inicio_perturbacao_s, color=RED, ls="--", lw=1.1)
        self._dist_text_cpu = ax.text(0, 0, "", color=RED, fontsize=12, ha="right")
        self.ln_cpu, = ax.plot([], [], color=BLUE, lw=2.2, label="CPU medida (%)")
        self.cur_cpu = ax.axvline(0, color=INK, lw=1.1)
        ax.set_title("Variável controlada: utilização da CPU", fontsize=12, color=INK, loc="left")
        ax.set_xlabel("Tempo (s)", color=INK_2, fontsize=12)
        ax.set_ylabel("Utilização da CPU (%)", color=INK_2, fontsize=12)
        self._cpu_legend = None

        # 6. Variável manipulada.
        ax = fig.add_axes([0.385, 0.32, 0.3, 0.24])
        self.ax_u = ax
        self._estilo_grafico(ax)
        ax.set_xlim(0, c.horizonte_s)
        ax.set_ylim(0, 1900)
        for lo, hi in ((p.max_limit_requests, 1900), (0, p.min_limit_requests)):
            ax.axhspan(lo, hi, fc="#fbe3e3", ec="#f0a8a8", hatch="//", lw=0, zorder=0)
        ax.axhline(p.max_limit_requests, color=INK_2, ls=":", lw=1.3)
        ax.axhline(p.min_limit_requests, color=INK_2, ls=":", lw=1.3)
        ax.text(89, 1240, "zona de saturação (L > 1.200)", fontsize=12, color=RED, ha="right")
        ax.text(89, 120, "zona de saturação (L < 300)", fontsize=12, color=RED, ha="right")
        self._dist_vline_u = ax.axvline(c.inicio_perturbacao_s, color=RED, ls="--", lw=1.1)
        self.ln_des, = ax.plot([], [], color=INK_2, lw=1.3, ls="--",
                               label="Desejado")
        self.ln_ls, = ax.plot([], [], color=ORANGE, lw=2.2, label="Solicitado")
        self.ln_lef, = ax.plot([], [], color=GREEN, lw=2.0, label="Efetivo")
        self.sc_sat = ax.scatter([], [], s=10, color=RED, zorder=5, label="Saturação")
        self.cur_l = ax.axvline(0, color=INK, lw=1.1)
        ax.set_title("Variável manipulada: limite de concorrência", fontsize=12, color=INK, loc="left")
        ax.set_xlabel("Tempo (s)", color=INK_2, fontsize=12)
        ax.set_ylabel("Requisições concorrentes", color=INK_2, fontsize=12)
        ax.legend(loc="upper center", ncol=2, fontsize=12, frameon=True, framealpha=0.95, edgecolor=GRID,
                  columnspacing=1.0, handlelength=1.8)

        # 7. Requisitos.
        ax = fig.add_axes([0.695, 0.29, 0.298, 0.27])
        ax.set_axis_off()
        self._caixa(ax, 0, 0, 1, 1, ec=INK_2, lw=1.2)
        ax.text(0.04, 0.935, "Requisitos (avaliados durante a simulação)", fontsize=12, weight="bold", color=INK,
                transform=ax.transAxes, va="center")
        for x, h in ((0.04, "Requisito"), (0.48, "Meta"), (0.615, "Valor"), (0.815, "Status")):
            ax.text(x, 0.845, h, fontsize=12, weight="bold", color=INK_2, transform=ax.transAxes, va="center")
        ax.plot([0.03, 0.97], [0.81, 0.81], color=GRID, lw=1, transform=ax.transAxes)
        self.req_rows = []
        for i in range(5):
            y = 0.725 - i * 0.135
            nome = ax.text(0.04, y, "", fontsize=12, color=INK, transform=ax.transAxes, va="center")
            meta = ax.text(0.48, y, "", fontsize=12, color=INK, transform=ax.transAxes, va="center")
            val = ax.text(0.615, y, "", fontsize=12, color=INK, transform=ax.transAxes, va="center")
            caixa = self.FancyBboxPatch((0.80, y - 0.042), 0.19, 0.084, boxstyle="round,pad=0,rounding_size=0.015",
                                        transform=ax.transAxes, lw=1.2)
            ax.add_patch(caixa)
            st = ax.text(0.895, y, "", fontsize=12, weight="bold", ha="center", transform=ax.transAxes, va="center")
            self.req_rows.append((nome, meta, val, caixa, st))
        self._assinatura = None
        self.txt_req_nota = ax.text(0.04, 0.045, "Métricas: 0–45 s · recuperação: 18 s (meta do grupo)",
                                    fontsize=12, color=MUTED, transform=ax.transAxes, linespacing=1.3)

        # Elementos dinâmicos redesenhados a cada quadro (blitting).
        self.dinamicos = [
            self.txt_vars, self.txt_crono, self.crono, self.crono_tick, *self.req, self.gauge, self.mk_ls,
            self.mk_des, self.txt_ls, self.txt_lef, self.txt_sat, self.adm_alerta, self.txt_cpu, self.tm_grade,
            self.tm_area, self.tm_linha,
            self.ln_cpu, self.cur_cpu, self.ln_des, self.ln_ls, self.ln_lef, self.sc_sat, self.cur_l,
            *[row[2] for row in self.req_rows],
        ]

        # Aplica conteúdo dependente da configuração (equação, limites, legenda).
        self._atualizar_estatico()

    # ------------------------------------------------------------------ atualização estática
    def _atualizar_estatico(self) -> None:
        c, k, p = self.cenario, self.controlador, self.p

        # Equação do controlador.
        self.eq_titulo.set_text(f"Controlador {k.nome} (ganhos em uso)")
        kd_str = "0" if k.kd == 0 else _num(k.kd).replace(",", "{,}")
        eq = (rf"$C(s) = {_num(k.kp).replace(',', '{,}')} + "
              rf"\dfrac{{{_num(k.ki).replace(',', '{,}')}}}{{s}} + {kd_str}\,s$")
        self.eq_valores.set_text(eq)
        unid = (f"K_P = {_num(k.kp)} req/pp   ·   K_I = {_num(k.ki)} req/(pp·s)\n"
                f"K_D = {_num(k.kd)} req·s/pp")
        self.eq_unidades.set_text(unid)
        notas = ["Ts = 0,1 s · limite: 300–1.200 req inteiras"]
        if k.tf:
            notas.append(f"Derivada filtrada: T_f = {_num(k.tf)} s")
        notas.append("Anti-windup: integração condicional" if self.anti_windup else
                     "Anti-windup DESLIGADO")
        for i, nota_txt in enumerate(self.eq_notas):
            texto = notas[i] if i < len(notas) else ""
            nota_txt.set_text(texto)
            nota_txt.set_color(RED if "DESLIGADO" in texto else INK_2)

        # Referência e banda de ±2% no gráfico de CPU.
        ref = c.referencia_pct
        span = max(0.4, 0.02 * (ref - p.nominal_cpu_percent))
        self._ref_line.set_ydata([ref, ref])
        self._ref_line.set_label(f"Referência {br(ref, 0)}% (faixa ± 2%)")
        self._ref_band.remove()
        self._ref_band = self.ax_cpu.axhspan(ref - span, ref + span, color="#e9e9e6", zorder=0)

        # Linhas verticais da perturbação.
        self._dist_vline_cpu.set_xdata([c.inicio_perturbacao_s, c.inicio_perturbacao_s])
        self._dist_vline_u.set_xdata([c.inicio_perturbacao_s, c.inicio_perturbacao_s])

        # Limites do eixo e rótulo da perturbação no gráfico de CPU.
        y_max = max(80, ref + max(0, c.perturbacao_pp) + 4)
        y_min = min(35, ref - 10)
        self.ax_cpu.set_ylim(y_min, y_max)
        self._dist_text_cpu.set_position((c.inicio_perturbacao_s - 0.8, y_max - 3))
        self._dist_text_cpu.set_text(f"perturbação {'+' if c.perturbacao_pp >= 0 else ''}{br(c.perturbacao_pp, 0)} pp")

        # Legenda do gráfico de CPU precisa ser refeita quando o label muda.
        if self._cpu_legend is not None:
            self._cpu_legend.remove()
        self._cpu_legend = self.ax_cpu.legend(loc="lower right", fontsize=12, frameon=False)

        # Marcador do cronômetro (posição relativa da perturbação).
        xd = 0.05 + 0.9 * c.inicio_perturbacao_s / c.horizonte_s
        self.crono_tick.set_data([xd, xd], [0.07, 0.17])
        self._crono_tick_label.set_position((xd, 0.035))
        self._crono_tick_label.set_text(f"{br(c.inicio_perturbacao_s, 0)} s: perturbação")

    # ------------------------------------------------------------------ atualização por quadro
    def atualizar(self) -> None:
        sim, c, p = self.sim, self.cenario, self.p
        if sim.k == 0:
            sim.passo()
        e = sim.ultimo
        n = sim.k
        t, cpu = sim.t[:n], sim.cpu[:n]
        sat_txt = {"não": "não", "máximo": "máx. 1.200", "mínimo": "mín. 300"}[e.saturado]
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
        self.txt_crono.set_text(f"{br(e.t, 1)} / {br(c.horizonte_s, 1)} s" + (" (pausa)" if self.pausado else ""))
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

        # Fluxo de requisições.
        frac_pesadas = min(0.75, abs(e.perturbacao_pp) / 24) if ativa else 0.0
        for i, circ in enumerate(self.req):
            s = (self._fase + i / N_REQ) % 1.0
            pesada = ativa and ((i * 0.618) % 1.0) < frac_pesadas
            circ.center = (12 + 24 * s, 26 + 1.2 * math.sin(2 * math.pi * (s * 2 + i * 0.3)))
            circ.set(radius=1.35 if pesada else 0.85, color=RED if pesada else BLUE)
        self.leg_req.set_text("fluxo ∝ L_ef" + ("\n● carga extra" if ativa else ""))

        # Admissão.
        gx = self._gx
        self.gauge.set_width(gx(max(0.0, e.limite_efetivo)) - gx(0))
        self.mk_ls.set_data([gx(e.limite_solicitado)], [38.5])
        if e.saturado != "não":
            self.mk_des.set_data([gx(min(1300, max(0, e.limite_desejado)))], [38.5])
            self.adm_alerta.set_visible(True)
            self.txt_sat.set(text=f"SATURADO\npedido: {br(e.limite_desejado, 0)}", color=RED)
        else:
            self.mk_des.set_data([], [])
            self.adm_alerta.set_visible(False)
            self.txt_sat.set(text="sem saturação", color="#0a7d3b")
        self.txt_ls.set_text(f"▼ L_s = {br(e.limite_solicitado, 0)}")
        self.txt_lef.set_text(f"L_ef = {br(e.limite_efetivo, 0)}")

        # CPU estilo Gerenciador de Tarefas.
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
            nome.set_text({"Tempo de subida (10–90%)": "Subida (10–90%)",
                           "Tempo de acomodação (2%)": "Acomodação (2%)",
                           "Sobressinal máximo": "Sobressinal",
                           "Erro em regime permanente": "Erro permanente",
                           "Recuperação da perturbação": "Recuperação"}.get(req.nome, req.nome))
            meta.set_text(req.meta)
            val.set_text(req.valor)
            caixa.set(fc=fc, ec=cor)
            st.set(text=rotulo, color=cor)

    def avancar(self, dt_sim: float) -> None:
        if self.sim.terminou:
            return
        self._t_alvo += dt_sim
        self.sim.avancar_ate(self._t_alvo)
        e = self.sim.ultimo
        taxa = 0.12 + 0.55 * max(0.0, e.limite_efetivo - 300) / 900
        self._fase = (self._fase + taxa * dt_sim) % 1.0

    # ------------------------------------------------------------------ controles interativos
    def _montar_controles(self) -> None:
        from matplotlib.widgets import Button, CheckButtons, Slider

        fig = self.fig
        fig.text(0.012, 0.266, "Controles interativos",
                 fontsize=12.5, weight="bold", color=INK)
        fig.text(0.012, 0.238, "As teclas também funcionam. Qualquer alteração de cenário, "
                 "controlador ou ganhos reinicia a simulação.",
                 fontsize=12, color=MUTED)

        # ---------- Coluna 1: reprodução, cenário, controlador ----------
        fig.text(0.013, 0.207, "Reprodução", fontsize=12, weight="bold", color=INK_2)
        ax_play = fig.add_axes([0.013, 0.168, 0.055, 0.032])
        ax_restart = fig.add_axes([0.075, 0.168, 0.055, 0.032])
        ax_vmenos = fig.add_axes([0.137, 0.168, 0.045, 0.032])
        ax_vmais = fig.add_axes([0.187, 0.168, 0.045, 0.032])

        self.btn_play = Button(ax_play, "Pausar", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_restart = Button(ax_restart, "Reiniciar", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_vmenos = Button(ax_vmenos, "− vel.", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_vmais = Button(ax_vmais, "+ vel.", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_play.on_clicked(self._cb_play)
        self.btn_restart.on_clicked(self._cb_reiniciar)
        self.btn_vmenos.on_clicked(lambda _: self._mudar_velocidade(0.5))
        self.btn_vmais.on_clicked(lambda _: self._mudar_velocidade(2.0))

        fig.text(0.013, 0.138, "Cenário (resetam a simulação)", fontsize=12, weight="bold", color=INK_2)
        ax_cen1 = fig.add_axes([0.013, 0.100, 0.072, 0.032])
        ax_cen2 = fig.add_axes([0.092, 0.100, 0.072, 0.032])
        ax_cen3 = fig.add_axes([0.171, 0.100, 0.072, 0.032])
        self.btn_cen1 = Button(ax_cen1, "1 Nominal", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_cen2 = Button(ax_cen2, "2 Saturação", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_cen3 = Button(ax_cen3, "3 Queda", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_cen1.on_clicked(lambda _: self._selecionar_cenario("nominal"))
        self.btn_cen2.on_clicked(lambda _: self._selecionar_cenario("saturacao"))
        self.btn_cen3.on_clicked(lambda _: self._selecionar_cenario("queda"))

        fig.text(0.013, 0.070, "Controlador", fontsize=12, weight="bold", color=INK_2)
        ax_pi = fig.add_axes([0.013, 0.032, 0.055, 0.032])
        ax_pid = fig.add_axes([0.075, 0.032, 0.055, 0.032])
        ax_aw = fig.add_axes([0.140, 0.025, 0.105, 0.045])
        self.btn_pi = Button(ax_pi, "PI", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_pid = Button(ax_pid, "PID", color="#eef4fb", hovercolor="#dbe8f6")
        self.btn_pi.on_clicked(lambda _: self._selecionar_controlador("pi"))
        self.btn_pid.on_clicked(lambda _: self._selecionar_controlador("pid"))

        ax_aw.set_facecolor("#ffffff")
        for sp in ax_aw.spines.values():
            sp.set_visible(False)
        self.chk_aw = CheckButtons(ax_aw, ["Anti-windup"], [self.anti_windup])
        try:
            self.chk_aw.labels[0].set_fontsize(12)
        except Exception:
            pass
        self.chk_aw.on_clicked(self._cb_antiwindup)

        # ---------- Coluna 2: cenário (referência, perturbação, velocidade) ----------
        fig.text(0.295, 0.207, "Parâmetros do cenário", fontsize=12, weight="bold", color=INK_2)

        ax_sl_ref = fig.add_axes([0.345, 0.160, 0.30, 0.025])
        ax_sl_dist = fig.add_axes([0.345, 0.110, 0.30, 0.025])
        ax_sl_vel = fig.add_axes([0.345, 0.060, 0.30, 0.025])

        self.sl_ref = Slider(ax_sl_ref, "Referência (%)", 40.0, 90.0,
                             valinit=self.cenario.referencia_pct, valstep=1.0, color=BLUE)
        self.sl_dist = Slider(ax_sl_dist, "Perturbação (pp)", -10.0, 30.0,
                              valinit=self.cenario.perturbacao_pp, valstep=1.0, color=ORANGE)
        self.sl_vel = Slider(ax_sl_vel, "Velocidade (×)", 0.25, 16.0,
                             valinit=self.velocidade, valstep=0.25, color=GREEN)
        self.sl_ref.on_changed(self._cb_ref)
        self.sl_dist.on_changed(self._cb_dist)
        self.sl_vel.on_changed(self._cb_vel)
        for s in (self.sl_ref, self.sl_dist, self.sl_vel):
            s.label.set_fontsize(12)
            s.valtext.set_fontsize(12)

        # ---------- Coluna 3: ganhos do controlador ----------
        fig.text(0.700, 0.207, "Ganhos do controlador (reiniciam a simulação)",
                 fontsize=12, weight="bold", color=INK_2)

        ax_sl_kp = fig.add_axes([0.750, 0.160, 0.16, 0.025])
        ax_sl_ki = fig.add_axes([0.750, 0.110, 0.16, 0.025])
        ax_sl_kd = fig.add_axes([0.750, 0.060, 0.16, 0.025])

        self.sl_kp = Slider(ax_sl_kp, "Kp (req/pp)", 0.5, 60.0,
                            valinit=max(0.5, self.controlador.kp), valstep=0.5, color=BLUE)
        self.sl_ki = Slider(ax_sl_ki, "Ki (req/(pp·s))", 0.1, 20.0,
                            valinit=max(0.1, self.controlador.ki), valstep=0.1, color=BLUE)
        self.sl_kd = Slider(ax_sl_kd, "Kd (req·s/pp)", 0.5, 30.0,
                            valinit=max(0.5, self.controlador.kd) if self.controlador.kd else 10.0,
                            valstep=0.5, color=BLUE)
        self.sl_kp.on_changed(self._cb_ganho)
        self.sl_ki.on_changed(self._cb_ganho)
        self.sl_kd.on_changed(self._cb_ganho)
        for s in (self.sl_kp, self.sl_ki, self.sl_kd):
            s.label.set_fontsize(12)
            s.valtext.set_fontsize(12)
            # O valor acompanha a borda da figura mesmo ao redimensionar a janela.
            s.valtext.set_transform(fig.transFigure)
            s.valtext.set_position((0.985, s.ax.get_position().y0 + s.ax.get_position().height / 2))
            s.valtext.set_ha("right")
            s.valtext.set_va("center")
            s.valtext.set_clip_on(False)

        self._kd_padrao = 10.0
        self.txt_kd_nota = fig.text(0.750, 0.033,
                                    "", fontsize=12, color=MUTED)
        self._atualizar_disponibilidade_kd()

        for botao in (self.btn_play, self.btn_restart, self.btn_vmenos, self.btn_vmais,
                      self.btn_cen1, self.btn_cen2, self.btn_cen3, self.btn_pi, self.btn_pid):
            botao.label.set_fontsize(12)

        # Guarda referências para garbage collection.
        self._widgets = [self.btn_play, self.btn_restart, self.btn_vmenos, self.btn_vmais,
                         self.btn_cen1, self.btn_cen2, self.btn_cen3, self.btn_pi, self.btn_pid,
                         self.chk_aw, self.sl_ref, self.sl_dist, self.sl_vel,
                         self.sl_kp, self.sl_ki, self.sl_kd]

    def _atualizar_disponibilidade_kd(self) -> None:
        """Visualmente sinaliza quando Kd não está em uso (controlador PI)."""
        ativo = self.controlador.kd > 0
        self.sl_kd.poly.set_alpha(1.0 if ativo else 0.35)
        self.sl_kd.label.set_alpha(1.0 if ativo else 0.45)
        self.sl_kd.valtext.set_alpha(1.0 if ativo else 0.45)
        self.txt_kd_nota.set_text("" if ativo else "Kd inativo no PI; selecione PID.")

    def _atualizar_rotulo_play(self) -> None:
        self.btn_play.label.set_text("Continuar" if self.pausado else "Pausar")

    def _atualizar_rotulo_velocidade(self) -> None:
        """Mantém o slider de velocidade em sincronia com a variável interna."""
        if abs(self.sl_vel.val - self.velocidade) > 1e-9:
            self._slider_atualizando = True
            try:
                self.sl_vel.set_val(self.velocidade)
            finally:
                self._slider_atualizando = False

    def _sincronizar_sliders(self) -> None:
        """Depois de mudar cenário/controlador, atualiza sliders sem disparar callbacks."""
        self._slider_atualizando = True
        try:
            self.sl_ref.set_val(self.cenario.referencia_pct)
            self.sl_dist.set_val(self.cenario.perturbacao_pp)
            self.sl_kp.set_val(max(self.sl_kp.valmin, self.controlador.kp))
            self.sl_ki.set_val(max(self.sl_ki.valmin, self.controlador.ki))
            kd_val = self.controlador.kd if self.controlador.kd > 0 else self._kd_padrao
            self.sl_kd.set_val(max(self.sl_kd.valmin, kd_val))
        finally:
            self._slider_atualizando = False
        self._atualizar_disponibilidade_kd()

    # ---------- callbacks ----------
    def _cb_play(self, _event) -> None:
        self.pausado = not self.pausado
        self._ultimo_relogio = None
        self._atualizar_rotulo_play()
        self.fig.canvas.draw_idle()

    def _cb_reiniciar(self, _event) -> None:
        self._configurar(self.cenario, self.controlador, self.anti_windup)

    def _mudar_velocidade(self, fator: float) -> None:
        self.velocidade = min(16.0, max(0.25, self.velocidade * fator))
        self._atualizar_rotulo_velocidade()

    def _cb_vel(self, val) -> None:
        if self._slider_atualizando:
            return
        self.velocidade = float(val)

    def _cb_ref(self, val) -> None:
        if self._slider_atualizando:
            return
        novo = replace(self.cenario, referencia_pct=float(val))
        self._configurar(novo, self.controlador, self.anti_windup)

    def _cb_dist(self, val) -> None:
        if self._slider_atualizando:
            return
        novo = replace(self.cenario, perturbacao_pp=float(val))
        self._configurar(novo, self.controlador, self.anti_windup)

    def _cb_ganho(self, _val) -> None:
        if self._slider_atualizando:
            return
        novo = _construir_controlador(self.controlador.nome, self.sl_kp.val, self.sl_ki.val,
                                      self.sl_kd.val if self.controlador.nome.upper() == "PID" else 0.0,
                                      self.controlador.tf or TF_PADRAO)
        self._configurar(self.cenario, novo, self.anti_windup)

    def _cb_antiwindup(self, _label) -> None:
        self._configurar(self.cenario, self.controlador, not self.anti_windup)

    def _selecionar_cenario(self, chave: str) -> None:
        cen = CENARIOS[chave]
        # Preserva eventuais alterações de ganho feitas pelo usuário.
        self._configurar(cen, self.controlador, self.anti_windup)
        self._sincronizar_sliders()

    def _selecionar_controlador(self, chave: str) -> None:
        novo = CONTROLADORES[chave]
        self._configurar(self.cenario, novo, self.anti_windup)
        self._sincronizar_sliders()

    # ------------------------------------------------------------------ modo interativo
    def _quadro(self, _):
        agora = time.perf_counter()
        if self._ultimo_relogio is not None and not self.pausado:
            self.avancar(min(0.25, agora - self._ultimo_relogio) * self.velocidade)
        self._ultimo_relogio = agora
        self.atualizar()
        if self._assinatura_nova != self._assinatura:
            self._assinatura = self._assinatura_nova
            anim = getattr(self, "_anim", None)
            if anim is not None:
                anim._blit_cache.clear()
            self.fig.canvas.draw()
        return self.dinamicos

    def _tecla(self, ev) -> None:
        k = (ev.key or "").lower()
        if k == " ":
            self._cb_play(None)
        elif k == "r":
            self._cb_reiniciar(None)
        elif k in ("+", "="):
            self._mudar_velocidade(2.0)
        elif k in ("-", "_"):
            self._mudar_velocidade(0.5)
        elif k == "c":
            alvo = "pid" if self.controlador.nome == "PI" else "pi"
            self._selecionar_controlador(alvo)
        elif k == "a":
            # Reflete também no checkbox.
            try:
                self.chk_aw.set_active(0)       # alterna visualmente e dispara _cb_antiwindup
            except Exception:
                self._cb_antiwindup(None)
        elif k in ("1", "2", "3"):
            self._selecionar_cenario(list(CENARIOS)[int(k) - 1])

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
        self.fig.savefig(caminho, dpi=self.fig.dpi, facecolor="white")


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
