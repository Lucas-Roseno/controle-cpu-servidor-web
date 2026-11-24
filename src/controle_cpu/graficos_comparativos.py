"""Gráficos comparativos do item 26 (Integrante 4).

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.graficos_comparativos

Sobrepõe as respostas dos controladores adotados no mesmo cenário (referência de
65% em t = 0 e perturbação de +8 pp em t = 45 s) e grava em ``figures/comparacao/``:

- ``resposta_comparacao.png``: CPU e limite solicitado em 0–90 s;
- ``perturbacao_comparacao.png``: zoom na rejeição da perturbação (t ≥ 40 s);
- ``metricas_comparacao.png``: tr, ts, Mp, erro de regime e L_s máx, lidos de ``resultados/*.json``.

Quais controladores entram
--------------------------
- PI e PD: já existem no repositório.
- P e PID: entram sozinhos quando o módulo ``controle_cpu.controllers.p`` / ``.pid``
  expuser ``simular_adotado(t, p) -> (linear, restrito)``, ambos ``ClosedLoopResult`` de
  ``malha_fechada`` (veja ``pd.simular_adotado``). Sem isso, aparecem como pendentes.
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
from pathlib import Path
from typing import Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .controllers import pd as pd_module
from .controllers.pi import ADOPTED_GAINS as PI_GAINS
from .controllers.pi import DiscretePI
from .controllers.pi_analise import AQUA, BLUE, INK, INK_2, MUTED, ORANGE, YELLOW, _save, _style, br
from .malha_fechada import ClosedLoopResult, simulate_constrained, simulate_linear
from .model import ModelParameters, make_time_grid

Simulator = Callable[[np.ndarray, ModelParameters], tuple[ClosedLoopResult, ClosedLoopResult]]

ORDER = ("P", "PI", "PD", "PID")
COLORS = {"P": YELLOW, "PI": BLUE, "PD": ORANGE, "PID": AQUA}
EXTERNAL_MODULES = {"P": "controle_cpu.controllers.p", "PID": "controle_cpu.controllers.pid"}


def _simular_pi(t: np.ndarray, p: ModelParameters) -> tuple[ClosedLoopResult, ClosedLoopResult]:
    g = PI_GAINS
    return (simulate_linear(t, g.numerator, g.denominator, p),
            simulate_constrained(t, DiscretePI(g, "condicional"), p))


def available_simulators() -> tuple[dict[str, Simulator], list[str]]:
    """Controladores com simulação disponível e lista dos pendentes."""
    found: dict[str, Simulator] = {"PI": _simular_pi, "PD": pd_module.simular_adotado}
    for name, module_name in EXTERNAL_MODULES.items():
        try:
            fn = getattr(importlib.import_module(module_name), "simular_adotado")
        except (ImportError, AttributeError):
            continue
        found[name] = fn
    ordered = {name: found[name] for name in ORDER if name in found}
    return ordered, [name for name in ORDER if name not in found]


# --------------------------------------------------------------------------- figuras

def _plot_cpu(ax, runs: dict[str, tuple[ClosedLoopResult, ClosedLoopResult]], p: ModelParameters,
              t0: float = 0.0) -> None:
    for name, (lin, con) in runs.items():
        sel = lin.time_s >= t0
        ax.plot(lin.time_s[sel], lin.measured_cpu_percent[sel], color=COLORS[name], lw=2, label=f"{name} linear")
        ax.plot(con.time_s[sel], con.measured_cpu_percent[sel], color=COLORS[name], lw=1.4, ls="--",
                label=f"{name} restrito")
    band = 0.02 * p.reference_increment_pp
    ax.axhspan(p.target_cpu_percent - band, p.target_cpu_percent + band, color="#eeeeec", zorder=0)
    ax.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65%")
    ax.axvline(p.disturbance_start_s, color=MUTED, ls="--", lw=1)
    ax.set_ylabel("Utilização da CPU (%)")


def _plot_limit(ax, runs: dict[str, tuple[ClosedLoopResult, ClosedLoopResult]], p: ModelParameters,
                t0: float = 0.0) -> None:
    for name, (lin, con) in runs.items():
        sel = lin.time_s >= t0
        ax.plot(lin.time_s[sel], lin.requested_limit_requests[sel], color=COLORS[name], lw=2,
                label=f"{name} linear")
        ax.step(con.time_s[sel], con.requested_limit_requests[sel], where="post", color=COLORS[name], lw=1.4,
                ls="--", label=f"{name} restrito")
    for level in (p.min_limit_requests, p.max_limit_requests):
        ax.axhline(level, color=INK_2, ls=":", lw=1.2)
    ax.axvline(p.disturbance_start_s, color=MUTED, ls="--", lw=1)
    ax.set_ylabel("Limite solicitado (req.)")
    ax.set_xlabel("Tempo (s)")


def figure_response(runs, p: ModelParameters, path: Path) -> None:
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10.5, 7.6), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
    _plot_cpu(ac, runs, p)
    ac.set_ylim(38, 78)
    ac.set_title("Comparação: referência de 40% → 65% e perturbação de +8 pp em t = 45 s", color=INK, loc="left")
    ac.legend(loc="lower right", ncol=2, frameon=False, fontsize=8.5)
    _plot_limit(al, runs, p)
    al.text(0.5, p.max_limit_requests - 55, "máx. 1.200", color=INK_2, fontsize=9)
    al.text(0.5, p.min_limit_requests + 12, "mín. 300", color=INK_2, fontsize=9)
    al.set_ylim(250, 1300)
    _save(fig, path)


def figure_disturbance(runs, p: ModelParameters, path: Path) -> None:
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10.5, 7.2), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
    _plot_cpu(ac, runs, p, t0=40.0)
    ac.set_ylim(38, 78)
    ac.set_title("Rejeição da perturbação de +8 pp (t ≥ 45 s)", color=INK, loc="left")
    ac.legend(loc="lower right", ncol=2, frameon=False, fontsize=8.5)
    _plot_limit(al, runs, p, t0=40.0)
    al.set_ylim(250, 1300)
    _save(fig, path)


def _json_value(value) -> float:
    if value is None:
        return math.nan
    if value == "inf":
        return math.inf
    return float(value)


def figure_metrics(results_dir: Path, path: Path) -> list[str]:
    """Barras a partir de ``resultados/*.json`` (modelo linear). Retorna os controladores usados."""
    data = {}
    for name in ORDER:
        file = results_dir / f"{name.lower()}.json"
        if file.exists():
            data[name] = json.loads(file.read_text(encoding="utf-8"))["linear"]
    panels = [("tempo_subida_s", "Tempo de subida tr (s)", 8.0),
              ("tempo_acomodacao_s", "Tempo de acomodação ts (s)", 18.0),
              ("sobressinal_pct", "Sobressinal Mp (%)", 10.0),
              ("erro_regime_pp", "|Erro em regime| (pp)", 1.0),
              ("limite_solicitado_max_req", "L_s máximo solicitado (req.)", 1200.0),
              ("limite_solicitado_min_req", "L_s mínimo solicitado (req.)", 300.0)]
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 6.6), layout="constrained")
    names = list(data)
    for ax, (key, title, limit) in zip(axes.flat, panels):
        values = [abs(_json_value(data[n].get(key))) if key == "erro_regime_pp" else _json_value(data[n].get(key))
                  for n in names]
        bars = ax.bar(names, [0 if math.isnan(v) else v for v in values], color=[COLORS[n] for n in names], width=0.6)
        for bar, value in zip(bars, values):
            label = "N/A" if math.isnan(value) else br(value, 0 if "limite" in key else 2)
            ax.annotate(label, (bar.get_x() + bar.get_width() / 2, bar.get_height()), ha="center", va="bottom",
                        xytext=(0, 3), textcoords="offset points", fontsize=9, color=INK)
        ax.axhline(limit, color=INK_2, ls=":", lw=1.4)
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        _style(ax)
        ax.grid(axis="x", visible=False)
    fig.suptitle("Métricas do modelo linear (linha pontilhada = requisito)", color=INK, fontsize=12)
    offset = [n for n in names if abs(_json_value(data[n].get("erro_regime_pp"))) > 1.0]
    if offset:
        fig.get_layout_engine().set(rect=(0, 0.05, 1, 0.95))
        fig.text(0.01, 0.012, f"Atenção: tr, ts e Mp de {', '.join(offset)} são relativos ao valor final da própria malha, "
                              "que não chega a 65% (erro de regime > 1 pp). Não indicam desempenho melhor no seguimento.",
                 color=INK_2, fontsize=9, va="bottom")
    _save(fig, path)
    return names


def main() -> None:
    parser = argparse.ArgumentParser(description="Gráficos comparativos do item 26")
    parser.add_argument("--figures", type=Path, default=Path("figures/comparacao"))
    parser.add_argument("--resultados", type=Path, default=Path("resultados"))
    args = parser.parse_args()

    p = ModelParameters()
    t = make_time_grid(p)
    simulators, pending = available_simulators()
    runs = {name: fn(t, p) for name, fn in simulators.items()}
    figure_response(runs, p, args.figures / "resposta_comparacao.png")
    figure_disturbance(runs, p, args.figures / "perturbacao_comparacao.png")
    used = figure_metrics(args.resultados, args.figures / "metricas_comparacao.png")
    print(f"Figuras em {args.figures}/")
    print(f"Séries temporais: {', '.join(runs)}. Pendentes (sem simular_adotado): {', '.join(pending) or 'nenhum'}.")
    print(f"Barras (resultados/*.json): {', '.join(used)}.")


if __name__ == "__main__":
    main()
