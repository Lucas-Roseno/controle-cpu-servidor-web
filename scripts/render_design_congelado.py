"""Design congelado da interface gráfica (Laboratório, entrega de 24/11/2026).

Imagem estática de planejamento: sem animação e sem ligação com o backend.
Os números exibidos são um quadro congelado (t = 60 s) da simulação do PI
adotado, só para dar realismo ao esboço. Uso, na raiz do repositório:

    .venv/bin/python scripts/render_design_congelado.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from controle_cpu import ModelParameters, make_time_grid
from controle_cpu.controllers.pi import ADOPTED_GAINS, DiscretePI
from controle_cpu.malha_fechada import simulate_constrained
from controle_cpu.metricas import performance_summary

BLUE, ORANGE, AQUA, RED = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
INK, INK_2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8986", "#d9d8d4"
NOTE = "#6250d6"  # anotações do design (não fazem parte da interface)
SKY, OK = "#eef4fb", "#0a7d3b"
FRAME_S = 60.0


def br(x: float, nd: int = 1) -> str:
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


def badge(ax, x, y, n):
    ax.add_patch(Circle((x, y), 1.55, color=NOTE, zorder=20))
    ax.text(x, y, str(n), color="white", ha="center", va="center", fontsize=11, weight="bold", zorder=21)


def outline(ax, x0, y0, x1, y1):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=NOTE, lw=1.3, ls=(0, (4, 3)), zorder=15))


def box(ax, x0, y0, x1, y1, fc="white", ec=MUTED, lw=1.0, r=0.8, z=1):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z))


def arrow(ax, x0, y0, x1, y1, color=INK_2, lw=1.6, z=3):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=14,
                                 color=color, lw=lw, zorder=z))


def style_chart(ax):
    ax.grid(alpha=0.6, color=GRID, lw=0.7)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=INK_2, labelsize=8.5)


def render(out: Path) -> None:
    p = ModelParameters()
    t = make_time_grid(p)
    res = simulate_constrained(t, DiscretePI(ADOPTED_GAINS), p)
    s = performance_summary(t, res.measured_cpu_increment_pp, res.desired_increment_requests,
                            res.requested_increment_requests, p)
    k = int(np.searchsorted(t, FRAME_S))
    cpu, d = res.measured_cpu_percent[k], res.disturbance_pp[k]
    ls_req, l_ef = res.requested_limit_requests[k], res.admitted_limit_requests[k]
    shown = t <= FRAME_S

    fig = plt.figure(figsize=(16, 9), dpi=150, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 90)
    ax.axis("off")

    # ---------------------------------------------------------------- cabeçalho
    ax.text(2, 87.6, "Simulador — Controle da utilização de CPU em um servidor web (Tema 4)",
            fontsize=15, color=INK, weight="bold", va="center")
    ax.text(158, 87.6, "DESIGN CONGELADO · imagem estática · quadro de exemplo em t = 60 s",
            fontsize=9.5, color=NOTE, ha="right", va="center", weight="bold")

    # ---------------------------------------------------------------- painel do sistema
    box(ax, 1, 46, 110, 84.5, fc=SKY, ec="#c9d8ea", r=1.2)

    # 1. Variáveis de interesse (canto superior esquerdo) + cronômetro.
    box(ax, 2.5, 59.0, 36, 83, fc="white", ec=MUTED, z=4)
    lines = [
        f"t                  = {br(FRAME_S):>6} s",
        f"CPU medida         = {br(cpu):>6} %",
        "referência r       =   65,0 %",
        f"erro  e = r − z    = {br(65 - cpu, 2):>6} pp",
        f"carga extra  d     = {('+' + br(d)):>6} pp",
        f"limite solic. L_s  = {ls_req:>6.0f} req",
        f"limite efet.  L_ef = {l_ef:>6.0f} req",
        f"u = L_s − 300      = {ls_req - 300:>6.0f} req",
        "saturação          =    não",
    ]
    for i, line in enumerate(lines):
        ax.text(3.7, 81.0 - i * 2.42, line, family="monospace", fontsize=8.4, color=INK, va="center", zorder=5)
    box(ax, 2.5, 47.5, 36, 57.5, fc="white", ec=MUTED, z=4)
    ax.text(3.7, 55.6, "Cronômetro da simulação", fontsize=8.5, color=INK, weight="bold", va="center", zorder=5)
    px0, px1, py = 4.0, 34.5, 51.6
    ax.add_patch(Rectangle((px0, py), px1 - px0, 1.6, fc="#eeeeec", ec=MUTED, lw=0.8, zorder=5))
    ax.add_patch(Rectangle((px0, py), (px1 - px0) * FRAME_S / 90, 1.6, fc=BLUE, ec="none", zorder=6))
    xd = px0 + (px1 - px0) * 45 / 90
    ax.plot([xd, xd], [py - 0.7, py + 2.3], color=RED, lw=1.6, zorder=7)
    ax.text(xd, py - 1.9, "45 s: perturbação", fontsize=7, color=RED, ha="center", zorder=7)
    ax.text(px1, py + 3.2, f"{br(FRAME_S)} / 90,0 s", fontsize=8, color=INK, ha="right", zorder=7)

    # 3. Perturbação: faixa de alerta no topo do painel.
    box(ax, 38, 76.3, 108.5, 83, fc="#fdecec", ec=RED, lw=1.2, z=4)
    ax.text(39.5, 81.0, "⚠ PERTURBAÇÃO ATIVA desde t = 45 s: a carga por requisição aumenta (+8 pp de CPU)",
            fontsize=9.3, color=RED, weight="bold", va="center", zorder=5)
    ax.text(39.5, 78.2, "Representada por requisições pesadas (círculos vermelhos maiores) e pela parte vermelha "
            "nas barras da CPU.", fontsize=8, color=INK, va="center", zorder=5)

    # 2. Sistema: usuários → admissão → servidor → medição da CPU.
    for j, yy in enumerate((64.5, 59.5)):
        cx = 40.3 + 2.6 * j
        ax.add_patch(Circle((cx, yy + 1.6), 0.85, fc=INK_2, ec="none", zorder=4))
        ax.add_patch(FancyBboxPatch((cx - 1.15, yy - 1.3), 2.3, 2.0, boxstyle="round,pad=0,rounding_size=0.8",
                                    fc=INK_2, ec="none", zorder=4))
    ax.text(41.5, 68.6, "Usuários", fontsize=8.3, color=INK_2, ha="center")
    arrow(ax, 44.5, 61, 55, 61)
    ax.text(49.5, 56.6, "requisições\nHTTP", fontsize=7.8, color=INK_2, ha="center", va="center")
    for x, heavy in zip(np.linspace(45.6, 53.0, 5), (False, True, False, True, False)):
        ax.add_patch(Circle((x, 61), 0.95 if heavy else 0.62, fc=RED if heavy else BLUE, ec="white", lw=0.8, zorder=5))

    box(ax, 55, 49, 68.5, 73.5, fc="white", ec=INK_2, z=4)
    ax.text(61.75, 71.4, "Admissão", fontsize=9.5, color=INK, ha="center", weight="bold", zorder=5)
    ax.text(61.75, 69.0, "limite de concorrência", fontsize=7.6, color=INK_2, ha="center", zorder=5)
    gx0, gx1, gy = 56.3, 67.2, 60.5
    ax.add_patch(Rectangle((gx0, gy), gx1 - gx0, 2.4, fc="#eeeeec", ec=MUTED, lw=0.8, zorder=5))
    ax.add_patch(Rectangle((gx0, gy), (gx1 - gx0) * l_ef / 1200, 2.4, fc=AQUA, ec="none", zorder=6))
    for lim in (300, 1200):
        xx = gx0 + (gx1 - gx0) * lim / 1200
        ax.plot([xx, xx], [gy - 0.6, gy + 3.0], color=INK, lw=1.2, zorder=7)
    xs = gx0 + (gx1 - gx0) * ls_req / 1200
    ax.plot([xs], [gy + 3.5], marker="v", color=ORANGE, ms=7, zorder=7)
    for lim, label in ((0, "0"), (300, "300"), (1200, "1200")):
        ax.text(gx0 + (gx1 - gx0) * lim / 1200, gy - 1.9, label, fontsize=6.8, color=INK_2, ha="center", zorder=5)
    ax.text(61.75, 54.4, f"▼ L_s = {ls_req:.0f}", fontsize=8, color=ORANGE, ha="center", zorder=5, weight="bold")
    ax.text(61.75, 51.6, f"barra: L_ef = {l_ef:.0f}", fontsize=8, color=AQUA, ha="center", zorder=5, weight="bold")

    arrow(ax, 68.5, 61, 71.5, 61)
    box(ax, 71.5, 49, 84, 73.5, fc="#2b2f36", ec="#2b2f36", r=0.8, z=4)
    ax.text(77.75, 71.3, "Servidor web", fontsize=8.8, color="white", ha="center", weight="bold", zorder=5)
    for i in range(3):
        y0 = 65.2 - i * 3.6
        ax.add_patch(Rectangle((72.8, y0), 9.9, 2.6, fc="#454b55", ec="#5a616c", lw=0.8, zorder=5))
        for j in range(3):
            ax.add_patch(Circle((73.9 + j * 1.1, y0 + 1.3), 0.33, fc=AQUA if j < 2 else ORANGE, zorder=6))
        ax.plot([77.6, 81.8], [y0 + 1.3, y0 + 1.3], color="#7a828e", lw=1.2, zorder=6)
    chip_heat = (cpu - 40) / 60
    ax.add_patch(Rectangle((75.3, 51.0), 4.9, 3.6, fc=plt.cm.Oranges(0.35 + 0.6 * chip_heat), ec="white", lw=1, zorder=6))
    for j in range(4):
        for yy in (50.5, 55.1):
            ax.plot([75.9 + j * 1.25, 75.9 + j * 1.25], [yy, yy + 0.45], color="white", lw=1, zorder=6)
    ax.text(77.75, 52.8, "CPU", fontsize=7.5, color=INK, ha="center", va="center", weight="bold", zorder=7)

    arrow(ax, 84, 61, 86.5, 61)

    # Gerenciador de tarefas: histórico da CPU com a carga extra em vermelho.
    box(ax, 86.5, 48, 108.5, 74.5, fc="white", ec=MUTED, z=4)
    ax.text(87.6, 72.6, "Uso da CPU", fontsize=9, color=INK, weight="bold", va="center", zorder=5)
    ax.text(107.6, 72.6, f"{br(cpu)}%", fontsize=13, color=BLUE, weight="bold", ha="right", va="center", zorder=5)
    bx0, bx1, by0, by1 = 89.5, 107.6, 52, 70
    ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc="#f6f6f4", ec=GRID, lw=0.8, zorder=5))
    for pct in (25, 50, 75, 100):
        yy = by0 + (by1 - by0) * pct / 100
        ax.plot([bx0, bx1], [yy, yy], color=GRID, lw=0.6, zorder=5)
        ax.text(bx0 - 0.3, yy, f"{pct}", fontsize=6.3, color=INK_2, ha="right", va="center", zorder=5)
    hist = np.arange(1, 61)  # últimos 60 s, uma barra por segundo
    width = (bx1 - bx0) / hist.size
    for i, tt in enumerate(hist):
        kk = int(np.searchsorted(t, tt))
        base = res.measured_cpu_percent[kk] - res.disturbance_pp[kk]
        extra = res.disturbance_pp[kk]
        x = bx0 + i * width + 0.04
        h_base = (by1 - by0) * base / 100
        ax.add_patch(Rectangle((x, by0), width - 0.08, h_base, fc=BLUE, ec="none", zorder=6))
        if extra > 0:
            ax.add_patch(Rectangle((x, by0 + h_base), width - 0.08, (by1 - by0) * extra / 100, fc=RED, ec="none", zorder=6))
    yref = by0 + (by1 - by0) * 0.65
    ax.plot([bx0, bx1], [yref, yref], color=INK, lw=1.1, ls=(0, (3, 2)), zorder=7)
    ax.text(bx0 + 0.4, yref + 0.8, "ref 65%", fontsize=6.8, color=INK, zorder=7)
    ax.add_patch(Rectangle((87.6, 49.1), 1.2, 1.2, fc=BLUE, zorder=6))
    ax.text(89.2, 49.7, "carga", fontsize=7, color=INK_2, va="center", zorder=6)
    ax.add_patch(Rectangle((94.5, 49.1), 1.2, 1.2, fc=RED, zorder=6))
    ax.text(96.1, 49.7, "carga extra (+8 pp)", fontsize=7, color=INK_2, va="center", zorder=6)

    # ---------------------------------------------------------------- equação
    box(ax, 112, 66.5, 159, 84.5, fc="white", ec=INK_2, lw=1.2)
    ax.text(113.5, 82.3, "Controlador PI (ganhos fixos do projeto)", fontsize=9.5, color=INK, weight="bold", va="center")
    ax.text(135.5, 77.4, r"$C(s) = K_P + \frac{K_I}{s} + K_D\,s$", fontsize=17, color=INK, ha="center", va="center")
    ax.text(135.5, 72.2, r"$C(s) = 22 + \frac{6{,}6}{s} + 0\,s$", fontsize=17, color=BLUE, ha="center", va="center")
    ax.text(135.5, 68.2, "K_P = 22 req/pp   ·   K_I = 6,6 req/(pp·s)   ·   K_D = 0",
            fontsize=8.3, color=INK_2, ha="center", va="center")

    # ---------------------------------------------------------------- legenda do design
    box(ax, 112, 45.5, 159, 64.5, fc="#f3f1fd", ec=NOTE, lw=1.0)
    ax.text(113.5, 62.4, "Legenda do design (não aparece na interface)", fontsize=9, color=NOTE, weight="bold", va="center")
    legend = [
        "1  Variáveis de interesse e cronômetro (a cada passo)",
        "2  Sistema animado: usuários → admissão → servidor → CPU",
        "3  Perturbação: alerta, requisições pesadas, barra vermelha",
        "4  Equação do controlador (imagem estática)",
        "5  Variável controlada: CPU (%) com referência e faixa",
        "6  Variável manipulada: limite, com zonas de saturação",
        "7  Requisitos: atendido / não atendido em tempo real",
    ]
    for i, item in enumerate(legend):
        y = 59.8 - i * 1.95
        ax.add_patch(Circle((114.6, y), 0.8, color=NOTE))
        ax.text(114.6, y, item[0], color="white", fontsize=7.5, ha="center", va="center", weight="bold")
        ax.text(116.2, y, item[3:], fontsize=8, color=INK, va="center")
    ax.text(113.5, 46.6, "Gráficos e barras crescem com o tempo; o cursor marca t atual.",
            fontsize=7.6, color=NOTE, va="center", style="italic")

    # ---------------------------------------------------------------- gráficos
    a1 = fig.add_axes([6 / 160, 6.5 / 90, 47 / 160, 33 / 90])
    a2 = fig.add_axes([66 / 160, 6.5 / 90, 42 / 160, 33 / 90])
    for a in (a1, a2):
        style_chart(a)
        a.set_xlim(0, 90)
        a.axvline(FRAME_S, color=INK, lw=1.1, alpha=0.8)
        a.axvline(p.disturbance_start_s, color=RED, lw=1, ls="--")
        a.set_xlabel("Tempo (s)", color=INK_2, fontsize=9)
    a1.axhspan(64.5, 65.5, color="#eeeeec", zorder=0)
    a1.plot(t[shown], res.measured_cpu_percent[shown], color=BLUE, lw=2, label="CPU medida (%)")
    a1.axhline(65, color=INK_2, ls=":", lw=1.4, label="Referência 65% (faixa ± 0,5%)")
    a1.set_ylim(35, 80)
    a1.set_ylabel("Utilização da CPU (%)", color=INK_2, fontsize=9)
    a1.set_title("Variável controlada: utilização da CPU", fontsize=10, color=INK, loc="left")
    a1.text(45.8, 77, "perturbação +8 pp", color=RED, fontsize=8)
    a1.text(FRAME_S + 0.8, 36, "t atual", color=INK, fontsize=8, va="bottom")
    a1.legend(loc="upper left", fontsize=8, frameon=False)

    a2.axhspan(1200, 1400, facecolor="#fbe3e3", hatch="///", edgecolor="#f0b4b4", lw=0, zorder=0)
    a2.axhspan(100, 300, facecolor="#fbe3e3", hatch="///", edgecolor="#f0b4b4", lw=0, zorder=0)
    a2.text(1, 1290, "zona de saturação (L_s > 1.200)", fontsize=8, color=RED)
    a2.text(1, 190, "zona de saturação (L_s < 300)", fontsize=8, color=RED)
    a2.step(t[shown], res.requested_limit_requests[shown], where="post", color=ORANGE, lw=2,
            label="L_s solicitado (após saturação)")
    a2.plot(t[shown], res.admitted_limit_requests[shown], color=AQUA, lw=2, label="L_ef efetivo")
    a2.axhline(1200, color=INK_2, ls=":", lw=1.2)
    a2.axhline(300, color=INK_2, ls=":", lw=1.2)
    a2.set_ylim(100, 1400)
    a2.set_ylabel("Requisições concorrentes", color=INK_2, fontsize=9)
    a2.set_title("Variável manipulada: limite de concorrência", fontsize=10, color=INK, loc="left")
    a2.legend(loc="lower left", bbox_to_anchor=(0.1, 0.17), fontsize=8, frameon=False)

    # ---------------------------------------------------------------- requisitos
    box(ax, 112, 3, 159, 43.5, fc="white", ec=INK_2, lw=1.2)
    ax.text(113.5, 41.2, "Requisitos (avaliados durante a simulação)", fontsize=9.5, color=INK, weight="bold", va="center")
    cols = (113.5, 133.5, 140.5, 149.8)
    for x, h in zip(cols, ("Requisito", "Meta", "Medido", "Status")):
        ax.text(x, 37.6, h, fontsize=8.3, color=INK_2, weight="bold", va="center")
    ax.plot([113, 158], [36.3, 36.3], color=GRID, lw=1)
    rows = [
        ("Tempo de subida (10–90%)", "≤ 8 s", f"{br(s['tempo_subida_s'], 2)} s"),
        ("Tempo de acomodação (2%)", "≤ 18 s", f"{br(s['tempo_acomodacao_s'], 2)} s"),
        ("Sobressinal máximo", "≤ 10 %", f"{br(s['sobressinal_pct'], 2)} %"),
        ("Erro em regime", "≤ 1 pp", f"{br(abs(s['erro_regime_pp']), 2)} pp"),
        ("Recuperação da perturbação", "≤ 18 s*", f"{br(s['recuperacao_perturbacao_s'], 2)} s"),
    ]
    for i, (name, goal, value) in enumerate(rows):
        y = 33.6 - i * 4.4
        ax.text(cols[0], y, name, fontsize=8.6, color=INK, va="center")
        ax.text(cols[1], y, goal, fontsize=8.6, color=INK, va="center")
        ax.text(cols[2], y, value, fontsize=8.6, color=INK, va="center", family="monospace")
        box(ax, cols[3] - 0.5, y - 1.4, 158.2, y + 1.4, fc="#e3f4ea", ec=OK, lw=0.8, r=0.5, z=2)
        ax.text(cols[3] + 0.4, y, "✓ ATENDE", fontsize=7.9, color=OK, weight="bold", va="center", zorder=3)
    ax.text(113.5, 8.6, "* meta proposta pelo grupo: voltar a 65 ± 0,5% em até 18 s após t = 45 s.",
            fontsize=7.4, color=INK_2, va="center")
    ax.text(113.5, 6.2, "Status possíveis: ✓ ATENDE · ✗ NÃO ATENDE · … EM AVALIAÇÃO (antes do evento).",
            fontsize=7.4, color=INK_2, va="center")

    # ---------------------------------------------------------------- marcações do design
    outline(ax, 2.0, 46.8, 36.5, 83.5); badge(ax, 2.6, 83.2, 1)
    outline(ax, 37.5, 47.3, 109.2, 75.6); badge(ax, 37.9, 75.3, 2)
    outline(ax, 37.5, 75.9, 109.2, 83.5); badge(ax, 37.9, 83.2, 3)
    outline(ax, 111.5, 66.0, 159.5, 85.0); badge(ax, 112.0, 84.7, 4)
    outline(ax, 1.5, 1.0, 56.0, 44.5); badge(ax, 2.0, 44.2, 5)
    outline(ax, 58.0, 1.0, 110.0, 44.5); badge(ax, 58.4, 44.2, 6)
    outline(ax, 111.5, 2.5, 159.5, 44.0); badge(ax, 112.0, 43.8, 7)

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, facecolor="white")
    plt.close(fig)
    print(f"Design salvo em {out}")


if __name__ == "__main__":
    render(Path("figures/interface/design_congelado.png"))
