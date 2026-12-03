"""Renderiza o diagrama de blocos tradicional do Tema 4 em SVG e PNG."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle


def render(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(16, 5.4), dpi=200)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 5.4)
    ax.set_aspect("equal")
    ax.axis("off")
    black = "#161616"
    lw = 2.0
    y = 3.0

    def line(x1, y1, x2, y2, arrow=False):
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>" if arrow else "-",
            mutation_scale=15, lw=lw, color=black, shrinkA=0, shrinkB=0,
        ))

    def box(x, w, label, fontsize=15):
        ax.add_patch(Rectangle((x, y - .43), w, .86, facecolor="white", edgecolor=black, lw=lw))
        ax.text(x + w / 2, y, label, ha="center", va="center", fontsize=fontsize, color=black)

    def summing(x, yy, left_sign, other_sign, other_side):
        """Somador clássico com X e sinais nos setores das entradas."""
        radius = .36
        diagonal = radius / 2**.5
        ax.add_patch(Circle((x, yy), radius, facecolor="white", edgecolor=black, lw=lw))
        ax.plot((x-diagonal, x+diagonal), (yy-diagonal, yy+diagonal), color=black, lw=1.25)
        ax.plot((x-diagonal, x+diagonal), (yy+diagonal, yy-diagonal), color=black, lw=1.25)
        ax.text(x-.205, yy, left_sign, ha="center", va="center", fontsize=15, color=black)
        offset = -.205 if other_side == "bottom" else .205
        ax.text(x, yy+offset, other_sign, ha="center", va="center", fontsize=15, color=black)

    def name(x, yy, label, ha="center"):
        """Nome do elemento, como pede o item 1 do enunciado."""
        ax.text(x, yy, label, ha=ha, va="center", fontsize=15, weight="bold", color=black)

    name(.18, y + .72, "Referência", ha="left")
    name(3.625, y + .64, "Controlador")
    name(6.15, y + .64, "Admissão")
    name(9.275, y + .64, "Resposta da CPU")
    name(11.84, 4.78, "Perturbação externa", ha="left")
    name(14.2, y + .72, "Utilização média da CPU")
    name(6.4, 1.66, "Sensor ideal")
    name(4.75, 4.62, "Limite de requisições concorrentes")

    ax.text(0.18, y + .26, r"$r(s)=25/s$", fontsize=16, color=black)
    line(.18, y, 1.49, y, arrow=True)
    summing(1.85, y, "+", "−", "bottom")
    line(2.21, y, 2.9, y, arrow=True)
    ax.text(2.53, y + .28, r"$e(s)$", fontsize=15, ha="center")
    box(2.9, 1.45, r"$C(s)$", 18)
    line(4.35, y, 5.15, y, arrow=True)
    ax.text(4.75, y + .20, r"$u(s)$", ha="center", fontsize=16)
    box(5.15, 2.0, r"$\frac{1}{2s+1}$", 20)
    line(7.15, y, 8.15, y, arrow=True)
    ax.text(7.65, y + .20, r"$x(s)$", ha="center", fontsize=16)
    box(8.15, 2.25, r"$\frac{0{,}04}{3s+1}$", 20)
    line(10.4, y, 11.31, y, arrow=True)
    ax.text(10.9, y + .20, r"$y(s)$", ha="center", fontsize=16)
    summing(11.67, y, "+", "+", "top")
    line(11.67, 4.65, 11.67, 3.36, arrow=True)
    ax.text(11.84, 4.35, r"$d(t)=8H(t-45)$", fontsize=15, color=black)
    line(12.03, y, 15.45, y, arrow=True)
    ax.text(14.45, y + .25, r"$z(s)=y(s)+d(s)$", ha="center", fontsize=15)
    ax.text(14.45, y - .32, r"$\mathrm{CPU}=40+z\ (\%)$", ha="center", fontsize=14)

    # Sensor ideal H(s)=1 e retorno negativo do sinal incremental medido.
    ax.add_patch(Circle((12.7, y), .055, color=black))
    line(12.7, y, 12.7, 1.05)
    line(12.7, 1.05, 7.1, 1.05, arrow=True)
    ax.add_patch(Rectangle((5.7, .65), 1.4, .8, facecolor="white", edgecolor=black, lw=lw))
    ax.text(6.4, 1.05, r"$H(s)=1$", ha="center", va="center", fontsize=16)
    line(5.7, 1.05, 1.85, 1.05)
    line(1.85, 1.05, 1.85, 2.64, arrow=True)

    ax.text(4.75, 4.20, r"$L_{sol}=300+u,\quad 300\leq L_{sol}\leq1200$",
            ha="center", fontsize=14, color=black)
    ax.text(7.65, 2.18, r"$L_{ef}=300+x$", ha="center", fontsize=13, color=black)
    ax.text(8.0, .18,
            "u, x: requisições incrementais   |   r, e, y, d, z: pontos percentuais   |   C(s): controlador a projetar",
            ha="center", fontsize=11.5, color=black)
    fig.subplots_adjust(left=.015, right=.985, bottom=.06, top=.98)
    for ext in ("svg", "png"):
        fig.savefig(out_dir / f"diagrama_blocos.{ext}", dpi=220, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    render(parser.parse_args().output_dir)
