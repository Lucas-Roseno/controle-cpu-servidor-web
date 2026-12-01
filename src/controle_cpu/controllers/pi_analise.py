"""Análise completa do PI (itens 16–24) e exportação para a tabela do item 25.

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.controllers.pi_analise

Gera figuras em ``figures/pi/``, as tabelas numéricas em
``docs/controladores/pi_resultados.md`` e ``resultados/pi.json``.
"""

from __future__ import annotations

import argparse
import itertools
import math
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ..comparacao import salvar_resultado
from ..malha_fechada import ClosedLoopResult, loop_polynomials, simulate_constrained, simulate_linear
from ..metricas import performance_summary, stability_margins
from ..model import ModelParameters, make_time_grid, simulate_open_loop, step_signal
from .pi import (
    ADOPTED_GAINS,
    ANTI_WINDUP_MODES,
    DESIGN_SIGMA,
    DESIGN_ZETA,
    DiscretePI,
    PIGains,
    closed_loop_poles,
    is_stable,
    ki_stability_limit,
    optimal_sigma,
    pole_placement_gains,
    routh_first_column,
)

# Paleta categórica validada (ordem fixa) e tinta de texto/linhas neutras.
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK_2, MUTED = "#0b0b0b", "#52514e", "#8a8986"

REQUIREMENTS = {"tr": 8.0, "ts": 18.0, "os": 10.0, "ess": 1.0, "pm": 45.0,
                "lmin": 300.0, "lmax": 1200.0}
AGGRESSIVE_GAINS = PIGains(kp=55.0, ki=16.0)  # ≈ pole_placement_gains(0.45): só para windup
WINDUP_LABELS = {"nenhum": "nenhum", "condicional": "integração condicional", "retrocalculo": "retrocálculo (Tt = Ti)"}


# --------------------------------------------------------------------------- avaliação

def evaluate_linear(g: PIGains, p: ModelParameters, t: np.ndarray) -> dict:
    """Simulação linear + métricas + margens para um conjunto de ganhos."""
    poly = loop_polynomials(g.numerator, g.denominator, p)
    stable = is_stable(g, p)
    margins = stability_margins(poly["L_num"], poly["L_den"]) if stable else None
    res = simulate_linear(t, g.numerator, g.denominator, p)
    final = p.reference_increment_pp if stable else None  # T(0) = 1 (tipo 1)
    summary = performance_summary(t, res.measured_cpu_increment_pp, res.desired_increment_requests,
                                  res.requested_increment_requests, p, final)
    return {"gains": g, "poles": closed_loop_poles(g, p), "stable": stable,
            "margins": margins, "summary": summary, "result": res}


def meets(summary: dict, pm: float | None, linear: bool = True) -> dict[str, bool]:
    lmax_key = "limite_solicitado_max_req" if linear else "limite_aplicado_max_req"
    lmin_key = "limite_solicitado_min_req" if linear else "limite_aplicado_min_req"
    return {
        "a_subida": summary["tempo_subida_s"] <= REQUIREMENTS["tr"],
        "b_acomodacao": summary["tempo_acomodacao_s"] <= REQUIREMENTS["ts"],
        "c_sobressinal": summary["sobressinal_pct"] <= REQUIREMENTS["os"],
        "d_erro": abs(summary["erro_regime_pp"]) <= REQUIREMENTS["ess"],
        "e_margem_fase": pm is not None and pm >= REQUIREMENTS["pm"],
        "f_limite": (summary[lmin_key] >= REQUIREMENTS["lmin"] - 1e-9
                     and summary[lmax_key] <= REQUIREMENTS["lmax"] + 1e-9),
    }


def constrained_summary(res: ClosedLoopResult, p: ModelParameters) -> dict:
    return performance_summary(res.time_s, res.measured_cpu_increment_pp, res.desired_increment_requests,
                               res.requested_increment_requests, p)


# --------------------------------------------------------------------------- formatação

def br(x: float, nd: int = 2) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "N/A"
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    if abs(x) < 0.5 * 10**-nd:
        x = 0.0
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


def br_poles(poles: np.ndarray, nd: int = 3) -> str:
    parts = []
    for pole in poles:
        if pole.imag > 1e-9:
            parts.append(f"{br(pole.real, nd)} ± j{br(pole.imag, nd)}")
        elif abs(pole.imag) <= 1e-9:
            parts.append(br(pole.real, nd))
    return "; ".join(parts)


def mark(ok: bool) -> str:
    return "sim" if ok else "**não**"


def md_table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


# --------------------------------------------------------------------------- figuras

def _style(ax) -> None:
    ax.grid(alpha=0.35, color="#d9d8d4", linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=INK_2)
    ax.xaxis.label.set_color(INK_2)
    ax.yaxis.label.set_color(INK_2)


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def figure_design_space(p: ModelParameters, t: np.ndarray, path: Path) -> None:
    zetas = np.linspace(0.45, 1.0, 45)
    families = [(DESIGN_SIGMA, "σ = 0,30 (família adotada)", BLUE),
                (optimal_sigma(p), "σ = 5/18 (partes reais iguais)", AQUA),
                (0.25, "σ = 1/4 (Ti = τ₂, cancelamento)", ORANGE)]
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.4), layout="constrained")
    panels = [("tempo_subida_s", "Tempo de subida (s)", REQUIREMENTS["tr"]),
              ("tempo_acomodacao_s", "Tempo de acomodação 2% (s)", REQUIREMENTS["ts"]),
              ("sobressinal_pct", "Sobressinal (%)", REQUIREMENTS["os"]),
              ("pm", "Margem de fase (°)", REQUIREMENTS["pm"]),
              ("limite_solicitado_max_req", "Limite máximo solicitado (req.)", REQUIREMENTS["lmax"]),
              ("sigma_min", "|Re| do polo mais lento (s⁻¹)", 4 / REQUIREMENTS["ts"])]
    for sigma, label, color in families:
        data = {key: [] for key, _, _ in panels}
        for z in zetas:
            ev = evaluate_linear(pole_placement_gains(z, sigma, p), p, t)
            for key in data:
                if key == "pm":
                    data[key].append(ev["margins"].phase_margin_deg)
                elif key == "sigma_min":
                    data[key].append(-ev["poles"].real.max())
                else:
                    data[key].append(ev["summary"][key])
        for ax, (key, _, _) in zip(axes.flat, panels):
            ax.plot(zetas, data[key], color=color, lw=2, label=label)
    for ax, (key, title, limit) in zip(axes.flat, panels):
        _style(ax)
        ax.axhline(limit, color=INK_2, ls=":", lw=1.4)
        ax.axvline(DESIGN_ZETA, color=MUTED, ls="--", lw=1)
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        ax.set_xlabel("ζ do par dominante")
    axes[0, 0].text(DESIGN_ZETA + 0.01, axes[0, 0].get_ylim()[1] * 0.92, "ζ = 0,7", color=INK_2, fontsize=9)
    axes[1, 2].text(0.46, 4 / REQUIREMENTS["ts"] + 0.004, "4/18 s⁻¹ (ts ≈ 18 s)", color=INK_2, fontsize=9)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False)
    fig.suptitle("Espaço de projeto do PI: linhas pontilhadas = requisitos", color=INK, fontsize=12)
    _save(fig, path)


def _track_branches(gains: np.ndarray, roots_fn) -> np.ndarray:
    """Ordena as raízes de cada ganho para formar ramos contínuos."""
    out = [np.sort_complex(roots_fn(gains[0]))]
    for kp in gains[1:]:
        r = roots_fn(kp)
        best = min(itertools.permutations(range(len(r))),
                   key=lambda perm: np.sum(np.abs(r[list(perm)] - out[-1])))
        out.append(r[list(best)])
    return np.array(out)


def figure_root_locus(p: ModelParameters, path: Path) -> None:
    """LGR em função de Kp com Ti do projeto adotado fixo (zero do PI em −Ki/Kp)."""
    ti = ADOPTED_GAINS.ti
    kps = np.concatenate([[0.0], np.logspace(-3, 3.3, 1500)])
    branches = _track_branches(kps, lambda kp: closed_loop_poles(PIGains(kp, kp / ti), p))
    fig, ax = plt.subplots(figsize=(8.6, 6.2), layout="constrained")
    _style(ax)
    # Região que atende OS ≤ 10% (ζ ≥ 0,591) e ts ≈ 4/σ ≤ 18 s (σ ≥ 0,222).
    zeta_min = -math.log(0.10) / math.sqrt(math.pi**2 + math.log(0.10) ** 2)
    sigma_min = 4 / REQUIREMENTS["ts"]
    height = 0.75
    slope = math.tan(math.acos(zeta_min))
    xs = np.array([-sigma_min, -0.9])
    ax.fill_between(xs, -np.minimum(slope * -xs, height), np.minimum(slope * -xs, height),
                    color="#d6e6f8", zorder=0, label="Região desejada (ζ ≥ 0,59 e σ ≥ 4/18)")
    for sign in (1, -1):
        ax.plot([0, -height / slope], [0, sign * height], color=MUTED, lw=1, ls="--")
    ax.axvline(-sigma_min, color=MUTED, lw=1, ls="--")
    for i in range(branches.shape[1]):
        ax.plot(branches[:, i].real, branches[:, i].imag, color=BLUE, lw=2,
                label=f"LGR (Kp de 0 a ∞, Ti = {br(ti)} s)" if i == 0 else None)
    open_poles = np.roots(np.polymul([1, 0], p.denominator))
    ax.plot(open_poles.real, open_poles.imag, "x", color=INK, ms=10, mew=2, label="Polos de malha aberta")
    ax.plot([ADOPTED_GAINS.zero], [0], "o", mfc="white", mec=INK, ms=9, mew=2, label=f"Zero do PI ({br(ADOPTED_GAINS.zero, 3)})")
    adopted = closed_loop_poles(ADOPTED_GAINS, p)
    ax.plot(adopted.real, adopted.imag, "s", color=ORANGE, ms=9, mec="white", mew=1.5,
            label=f"Polos adotados (Kp = {br(ADOPTED_GAINS.kp, 0)})")
    for pole in adopted:
        if pole.imag >= -1e-9:
            txt = f"{br(pole.real, 3)}" + (f" ± j{br(pole.imag, 3)}" if pole.imag > 1e-9 else "")
            ax.annotate(txt, (pole.real, pole.imag), xytext=(10, 10 if pole.imag > 0 else -18),
                        textcoords="offset points", color=INK, fontsize=9)
    centroid = (open_poles.real.sum() - ADOPTED_GAINS.zero) / 2
    ax.axvline(centroid, color=YELLOW, lw=1.2, ls="-.", label=f"Assíntota Re = {br(centroid, 3)}")
    ax.set_xlim(-0.9, 0.08)
    ax.set_ylim(-height, height)
    ax.set_xlabel("Re(s) (s⁻¹)")
    ax.set_ylabel("Im(s) (rad/s)")
    ax.set_title("LGR do sistema compensado com PI", color=INK, loc="left")
    ax.legend(loc="lower left", fontsize=8.5, frameon=False)
    _save(fig, path)


def figure_bode(p: ModelParameters, margins, path: Path) -> None:
    poly = loop_polynomials(ADOPTED_GAINS.numerator, ADOPTED_GAINS.denominator, p)
    w = np.logspace(-3, 1.5, 800)
    resp = np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w)
    mag = 20 * np.log10(np.abs(resp))
    phase = np.degrees(np.unwrap(np.angle(resp)))
    fig, (am, ap) = plt.subplots(2, 1, figsize=(8.6, 6.4), sharex=True, layout="constrained")
    for ax in (am, ap):
        _style(ax)
        ax.set_xscale("log")
        ax.axvline(margins.gain_crossover_rad_s, color=MUTED, ls="--", lw=1)
    am.semilogx(w, mag, color=BLUE, lw=2)
    am.axhline(0, color=INK_2, ls=":", lw=1.2)
    am.set_ylabel("|L(jω)| (dB)")
    am.set_title(f"Bode de L(s) = C(s)G(s), PI com Kp = {br(ADOPTED_GAINS.kp, 0)} e Ki = {br(ADOPTED_GAINS.ki, 1)}",
                 color=INK, loc="left")
    am.annotate(f"ωc = {br(margins.gain_crossover_rad_s, 3)} rad/s",
                (margins.gain_crossover_rad_s, 0), xytext=(12, 18), textcoords="offset points",
                color=INK, fontsize=9)
    ap.semilogx(w, phase, color=BLUE, lw=2)
    ap.axhline(-180, color=INK_2, ls=":", lw=1.2)
    phase_c = -180 + margins.phase_margin_deg
    ap.annotate("", xy=(margins.gain_crossover_rad_s, -180), xytext=(margins.gain_crossover_rad_s, phase_c),
                arrowprops={"arrowstyle": "<->", "color": ORANGE, "lw": 1.6})
    ap.text(margins.gain_crossover_rad_s * 1.15, (phase_c - 180) / 2,
            f"MF = {br(margins.phase_margin_deg, 1)}°", color=INK, fontsize=10)
    ap.text(1.2e-3, -172, "Fase > −180° em toda frequência finita ⇒ MG = ∞", color=INK_2, fontsize=9)
    ap.set_ylim(-190, -60)
    ap.set_ylabel("Fase (°)")
    ap.set_xlabel("ω (rad/s)")
    _save(fig, path)


def figure_response(p: ModelParameters, lin: ClosedLoopResult, con: ClosedLoopResult,
                    lin_summary: dict, path: Path) -> None:
    t = lin.time_s
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10, 7.2), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
        ax.axvline(p.disturbance_start_s, color=MUTED, ls="--", lw=1)
    band = 0.02 * p.reference_increment_pp
    ac.axhspan(p.target_cpu_percent - band, p.target_cpu_percent + band, color="#eeeeec", zorder=0)
    ac.plot(t, lin.measured_cpu_percent, color=BLUE, lw=2, label="Linear, sem restrições")
    ac.plot(t, con.measured_cpu_percent, color=ORANGE, lw=2, ls="--",
            label="Discreto (Ts = 0,1 s), saturação 300–1200 e limite inteiro")
    ac.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65% (Δ = 25 pp)")
    s = lin_summary
    ac.annotate(f"tr = {br(s['tempo_subida_s'])} s\nts = {br(s['tempo_acomodacao_s'])} s\n"
                f"Mp = {br(s['sobressinal_pct'])}%", xy=(18, 50), color=INK, fontsize=9.5)
    ac.annotate("+8 pp em t = 45 s\n(degrau na saída)", xy=(45, 73), xytext=(52, 70.5),
                color=INK, fontsize=9, arrowprops={"arrowstyle": "->", "color": INK_2})
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_ylim(38, 76)
    ac.set_title("Resposta do PI: referência de 40% → 65% e perturbação de +8 pp", color=INK, loc="left")
    ac.legend(loc="lower right", frameon=False, fontsize=9)
    al.plot(t, lin.requested_limit_requests, color=BLUE, lw=2, label="Limite solicitado (linear)")
    al.step(t, con.requested_limit_requests, where="post", color=ORANGE, lw=1.6, ls="--",
            label="Limite solicitado aplicado (inteiro)")
    al.plot(t, lin.admitted_limit_requests, color=AQUA, lw=2, label="Limite efetivo L_ef = 300 + x")
    for level in (p.min_limit_requests, p.max_limit_requests):
        al.axhline(level, color=INK_2, ls=":", lw=1.2)
    al.text(0.5, p.max_limit_requests - 45, "máx. 1.200", color=INK_2, fontsize=9)
    al.text(0.5, p.min_limit_requests + 15, "mín. 300", color=INK_2, fontsize=9)
    al.set_ylabel("Requisições concorrentes")
    al.set_xlabel("Tempo (s)")
    al.set_ylim(250, 1250)
    al.legend(loc="center right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_disturbance(p: ModelParameters, lin: ClosedLoopResult, con: ClosedLoopResult, path: Path) -> None:
    t = lin.time_s
    u_open = step_signal(t, p.equilibrium_command_requests)
    d = step_signal(t, p.disturbance_pp, p.disturbance_start_s)
    open_loop = simulate_open_loop(t, u_open, d, p)
    sel = t >= 40
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
        ax.axvline(p.disturbance_start_s, color=MUTED, ls="--", lw=1)
    band = 0.02 * p.reference_increment_pp
    ac.axhspan(p.target_cpu_percent - band, p.target_cpu_percent + band, color="#eeeeec", zorder=0)
    ac.plot(t[sel], open_loop.measured_cpu_percent[sel], color=YELLOW, lw=2,
            label="Malha aberta (u = 625 fixo)")
    ac.plot(t[sel], lin.measured_cpu_percent[sel], color=BLUE, lw=2, label="PI linear")
    ac.plot(t[sel], con.measured_cpu_percent[sel], color=ORANGE, lw=2, ls="--", label="PI com restrições")
    ac.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65%")
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_title("Rejeição da perturbação de +8 pp na saída (t ≥ 45 s)", color=INK, loc="left")
    ac.legend(loc="center right", frameon=False, fontsize=9)
    al.plot(t[sel], p.nominal_limit_requests + u_open[sel], color=YELLOW, lw=2, label="Malha aberta")
    al.plot(t[sel], lin.requested_limit_requests[sel], color=BLUE, lw=2, label="PI linear")
    al.step(t[sel], con.requested_limit_requests[sel], where="post", color=ORANGE, lw=1.6, ls="--",
            label="PI com restrições")
    al.axhline(p.nominal_limit_requests + 425, color=INK_2, ls=":", lw=1.2)
    al.text(80, 735, "725 = 300 + 17/0,04", color=INK_2, fontsize=9)
    al.set_ylabel("Limite solicitado (req.)")
    al.set_xlabel("Tempo (s)")
    al.legend(loc="center right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_windup(p: ModelParameters, t: np.ndarray, runs: dict[str, ClosedLoopResult],
                  lin: ClosedLoopResult, path: Path) -> None:
    sel = t <= 40
    colors = {"nenhum": ORANGE, "condicional": AQUA, "retrocalculo": YELLOW}
    names = {"nenhum": "Saturado, sem anti-windup", "condicional": "Saturado + integração condicional",
             "retrocalculo": "Saturado + retrocálculo (Tt = Ti)"}
    short = {"nenhum": "sem anti-windup", "condicional": "integração condicional", "retrocalculo": "retrocálculo"}
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10, 7), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
    ac.plot(t[sel], lin.measured_cpu_percent[sel], color=BLUE, lw=2, label="Linear (sem saturação)")
    al.plot(t[sel], lin.requested_limit_requests[sel], color=BLUE, lw=2, label="Linear: limite desejado")
    for mode, res in runs.items():
        ac.plot(t[sel], res.measured_cpu_percent[sel], color=colors[mode], lw=2, label=names[mode])
        al.plot(t[sel], p.nominal_limit_requests + res.desired_increment_requests[sel], color=colors[mode],
                lw=2, label=f"Desejado: {short[mode]}")
    al.step(t[sel], runs["nenhum"].requested_limit_requests[sel], where="post", color=INK_2, lw=1.4,
            ls="--", label="Aplicado, sem anti-windup (saturado em 1.200)")
    ac.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65%")
    al.axhline(p.max_limit_requests, color=INK_2, ls=":", lw=1.2)
    al.text(30, p.max_limit_requests + 30, "máx. 1.200", color=INK_2, fontsize=9)
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_title(f"Windup com um PI agressivo (Kp = {br(AGGRESSIVE_GAINS.kp, 0)}, "
                 f"Ki = {br(AGGRESSIVE_GAINS.ki, 0)}): efeito da saturação", color=INK, loc="left")
    ac.legend(loc="lower right", frameon=False, fontsize=9)
    al.set_ylabel("Limite (req.)")
    al.set_xlabel("Tempo (s)")
    al.legend(loc="upper right", frameon=False, fontsize=9)
    _save(fig, path)


# --------------------------------------------------------------------------- relatório

def _result_row(label: str, ev: dict) -> list[str]:
    g, s, m = ev["gains"], ev["summary"], ev["margins"]
    ok = meets(s, m.phase_margin_deg if m else None)
    return [label, br(g.kp), br(g.ki, 3), br(g.ti, 3), br_poles(ev["poles"]),
            br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]), br(s["sobressinal_pct"]),
            br(m.phase_margin_deg, 1) if m else "N/A", br(s["limite_solicitado_max_req"], 0),
            "sim" if all(ok.values()) else "**não** (" + ", ".join(k[0] for k, v in ok.items() if not v) + ")"]


def build_report(p: ModelParameters, t: np.ndarray, out_doc: Path, out_json: Path) -> dict:
    sigma = optimal_sigma(p)
    exact = pole_placement_gains(DESIGN_ZETA, DESIGN_SIGMA, p)
    equal_real = pole_placement_gains(DESIGN_ZETA, sigma, p)
    candidates = [
        ("Ti = τ₁ = 2 s (cancela −1/2), ζ = 0,7", pole_placement_gains(0.7, 1 / 6, p)),
        ("Ti = τ₂ = 3 s (cancela −1/3), ζ = 0,7", pole_placement_gains(0.7, 0.25, p)),
        ("σ = 5/18 (partes reais iguais), ζ = 0,7", equal_real),
        ("σ = 0,30, ζ = 0,6", pole_placement_gains(0.6, DESIGN_SIGMA, p)),
        ("σ = 0,30, ζ = 0,7 (exato)", exact),
        ("σ = 0,30, ζ = 0,8", pole_placement_gains(0.8, DESIGN_SIGMA, p)),
        ("**Adotado** (arredondado)", ADOPTED_GAINS),
    ]
    cand_rows = [_result_row(label, evaluate_linear(g, p, t)) for label, g in candidates]

    adopted = evaluate_linear(ADOPTED_GAINS, p, t)
    lin, s_lin, margins = adopted["result"], adopted["summary"], adopted["margins"]
    con = simulate_constrained(t, DiscretePI(ADOPTED_GAINS, "condicional"), p)
    s_con = constrained_summary(con, p)
    con_real = simulate_constrained(t, DiscretePI(ADOPTED_GAINS, "condicional"), p, saturate=True,
                                    integer_limit=False)
    s_con_real = constrained_summary(con_real, p)

    # Robustez: ±20% em cada parâmetro da planta, com os ganhos fixos.
    cancel = pole_placement_gains(0.7, 0.25, p)
    robust_designs = (ADOPTED_GAINS, equal_real, cancel)
    robust_rows = []
    for name, field, factor in [("Nominal", None, 1.0), ("k −20%", "gain_pp_per_request", 0.8),
                                ("k +20%", "gain_pp_per_request", 1.2), ("τ₁ −20%", "admission_time_s", 0.8),
                                ("τ₁ +20%", "admission_time_s", 1.2), ("τ₂ −20%", "cpu_time_s", 0.8),
                                ("τ₂ +20%", "cpu_time_s", 1.2)]:
        pv = p if field is None else replace(p, **{field: getattr(p, field) * factor})
        row = [name]
        for g in robust_designs:
            ev = evaluate_linear(g, pv, t)
            row += [br(ev["summary"]["tempo_acomodacao_s"]), br(ev["summary"]["sobressinal_pct"])]
        row.append(br(evaluate_linear(ADOPTED_GAINS, pv, t)["margins"].phase_margin_deg, 1))
        robust_rows.append(row)
    worst = [["Pior dos 8 cantos (±20% simultâneos)"]]
    corner_pm = []
    for g in robust_designs:
        ts_list, mp_list = [], []
        for fk, f1, f2 in itertools.product((0.8, 1.2), repeat=3):
            pv = replace(p, gain_pp_per_request=p.gain_pp_per_request * fk,
                         admission_time_s=p.admission_time_s * f1, cpu_time_s=p.cpu_time_s * f2)
            ev = evaluate_linear(g, pv, t)
            ts_list.append(ev["summary"]["tempo_acomodacao_s"])
            mp_list.append(ev["summary"]["sobressinal_pct"])
            if g is ADOPTED_GAINS:
                corner_pm.append(ev["margins"].phase_margin_deg)
        worst[0] += [br(max(ts_list)), br(max(mp_list))]
    worst[0].append(br(min(corner_pm), 1))
    robust_rows += worst

    # Discretização: período de atualização do controlador (sem saturação/arredondamento).
    disc_rows = []
    for ts in (0.1, 0.5, 1.0, 2.0):
        res = simulate_constrained(t, DiscretePI(ADOPTED_GAINS, "condicional"), p, saturate=False,
                                   integer_limit=False, update_period_s=ts)
        s = constrained_summary(res, p)
        disc_rows.append([br(ts, 1), br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]),
                          br(s["sobressinal_pct"]), br(s["recuperacao_perturbacao_s"]),
                          br(float(np.max(np.abs(res.measured_cpu_percent - lin.measured_cpu_percent))), 3)])

    # Windup com ganhos agressivos.
    agg_lin = evaluate_linear(AGGRESSIVE_GAINS, p, t)
    windup = {mode: simulate_constrained(t, DiscretePI(AGGRESSIVE_GAINS, mode), p) for mode in ANTI_WINDUP_MODES}
    windup_rows = [["Linear (sem saturação)", br(agg_lin["summary"]["tempo_subida_s"]),
                    br(agg_lin["summary"]["tempo_acomodacao_s"]), br(agg_lin["summary"]["sobressinal_pct"]),
                    br(agg_lin["summary"]["limite_solicitado_max_req"], 0), "0,00"]]
    for mode, res in windup.items():
        s = constrained_summary(res, p)
        windup_rows.append([f"Saturado, anti-windup: {WINDUP_LABELS[mode]}", br(s["tempo_subida_s"]),
                            br(s["tempo_acomodacao_s"]), br(s["sobressinal_pct"]),
                            br(s["limite_solicitado_max_req"], 0), br(100 * s["fracao_tempo_saturado"], 1)])

    # Efeito isolado do limite inteiro: mesma simulação com e sem arredondamento.
    rounding_effect = float(np.max(np.abs(con.measured_cpu_increment_pp - con_real.measured_cpu_increment_pp)))
    tail = t >= 80
    integer_ripple = float(np.ptp(con.measured_cpu_increment_pp[tail]))

    # ----------------------------------------------------------- texto gerado
    rf = routh_first_column(ADOPTED_GAINS, p)
    head_main = ["Cenário", "tr (s)", "ts (s)", "Mp (%)", "Erro antes de 45 s (pp)",
                 "Pico após 45 s (pp)", "Recuperação (s)", "Erro em 90 s (pp)",
                 "L_s máx/mín (req.)", "Saturou?"]

    def main_row(label: str, s: dict, desired: bool) -> list[str]:
        key = "solicitado" if desired else "aplicado"
        return [label, br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]), br(s["sobressinal_pct"]),
                br(s["erro_antes_perturbacao_pp"], 3), br(s["pico_perturbacao_pp"]),
                br(s["recuperacao_perturbacao_s"]), br(s["erro_final_pp"], 3),
                f"{br(s[f'limite_{key}_max_req'], 0)} / {br(s[f'limite_{key}_min_req'], 0)}",
                "sim" if s["saturou"] else "não"]

    ok_lin = meets(s_lin, margins.phase_margin_deg)
    ok_con = meets(s_con, margins.phase_margin_deg, linear=False)
    req_rows = [[name, desc, mark(ok_lin[k]), mark(ok_con[k])] for k, name, desc in [
        ("a_subida", "a. Subida 10–90%", f"≤ 8 s → {br(s_lin['tempo_subida_s'])} / {br(s_con['tempo_subida_s'])} s"),
        ("b_acomodacao", "b. Acomodação 2%", f"≤ 18 s → {br(s_lin['tempo_acomodacao_s'])} / {br(s_con['tempo_acomodacao_s'])} s"),
        ("c_sobressinal", "c. Sobressinal", f"≤ 10% → {br(s_lin['sobressinal_pct'])} / {br(s_con['sobressinal_pct'])}%"),
        ("d_erro", "d. Erro em regime", f"≤ 1 pp → {br(abs(s_lin['erro_regime_pp']), 3)} / {br(abs(s_con['erro_regime_pp']), 3)} pp"),
        ("e_margem_fase", "e. Margem de fase", f"≥ 45° → {br(margins.phase_margin_deg, 1)}°"),
        ("f_limite", "f. Limite 300–1.200", f"{br(s_lin['limite_solicitado_min_req'], 0)}–{br(s_lin['limite_solicitado_max_req'], 0)} / "
                                             f"{br(s_con['limite_aplicado_min_req'], 0)}–{br(s_con['limite_aplicado_max_req'], 0)} req."),
    ]]

    doc = f"""# PI — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pi_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pi.md](pi.md).

## Ganhos adotados

- `Kp = {br(ADOPTED_GAINS.kp)} req/pp`, `Ki = {br(ADOPTED_GAINS.ki, 3)} req/(pp·s)`, `Ti = Kp/Ki = {br(ADOPTED_GAINS.ti, 4)} s`, zero do PI em `s = {br(ADOPTED_GAINS.zero, 3)} s⁻¹`.
- Valores exatos da alocação (σ = {br(DESIGN_SIGMA)}, ζ = {br(DESIGN_ZETA, 1)}, p₃ = 5/6 − 2σ = {br(5 / 6 - 2 * DESIGN_SIGMA, 4)}): `Kp = {br(exact.kp, 3)}`, `Ki = {br(exact.ki, 4)}`.
- Equação característica: `6s³ + 5s² + {br(1 + 0.04 * ADOPTED_GAINS.kp, 2)}s + {br(0.04 * ADOPTED_GAINS.ki, 3)} = 0`.
- Polos de malha fechada: `{br_poles(adopted["poles"], 4)}` s⁻¹.
- Primeira coluna de Routh: `{", ".join(br(v, 4) for v in rf)}` (todos positivos ⇒ estável).
  Limite de estabilidade para `Kp = {br(ADOPTED_GAINS.kp, 0)}`: `0 < Ki < {br(ki_stability_limit(ADOPTED_GAINS.kp, p), 2)} req/(pp·s)`.
- Margens: MG = {br(margins.gain_margin_db)} dB, MF = {br(margins.phase_margin_deg, 2)}° em ωc = {br(margins.gain_crossover_rad_s, 4)} rad/s.

## Candidatos de sintonia (modelo linear)

O cancelamento ocorre quando o zero do PI, `−1/Ti`, coincide com um polo da planta.

{md_table(["Projeto", "Kp (req/pp)", "Ki (req/(pp·s))", "Ti (s)", "Polos de MF (s⁻¹)", "tr (s)", "ts (s)",
           "Mp (%)", "MF (°)", "L_s máx (req.)", "Atende a–f?"], cand_rows)}

## Desempenho do PI adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PI discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200], arredondamento para inteiro e integração condicional.

{md_table(head_main, [main_row("Linear", s_lin, True),
                      main_row("Restrito (saturação + inteiro)", s_con, False),
                      main_row("Restrito, sem arredondamento", s_con_real, False)])}

Escala absoluta: CPU final `40 + 25 = 65%`; pico de `{br(s_lin["cpu_max_pct"], 2)}%` no instante da perturbação
(sobressinal da referência: `{br(40 + 25 * (1 + s_lin["sobressinal_pct"] / 100), 2)}%`).
Efeito do limite inteiro: desvio máximo de `{br(rounding_effect, 3)} pp` em relação ao mesmo PI sem arredondamento; oscilação residual em 80–90 s de `{br(integer_ripple, 4)} pp` (pico a pico).

### Atendimento aos requisitos (linear / restrito)

{md_table(["Requisito", "Valor (linear / restrito)", "Linear", "Restrito"], req_rows)}

## Robustez a erros de modelo (ganhos fixos, linear)

{md_table(["Planta", "ts adotado", "Mp adotado", "ts σ = 5/18", "Mp σ = 5/18",
           "ts cancel.", "Mp cancel.", "MF adotado"], robust_rows)}

"Adotado": Kp = {br(ADOPTED_GAINS.kp, 0)}, Ki = {br(ADOPTED_GAINS.ki, 1)}. "σ = 5/18": Kp = {br(equal_real.kp)}, Ki = {br(equal_real.ki, 3)}.
"Cancel.": Ti = 3 s, Kp = {br(cancel.kp)}. Tempos em s, Mp em %, MF em graus.

## Período de atualização do controlador (sem saturação nem arredondamento)

{md_table(["Ts (s)", "tr (s)", "ts (s)", "Mp (%)", "Recuperação (s)", "Desvio máx. vs. contínuo (pp)"], disc_rows)}

## Windup: PI agressivo (Kp = {br(AGGRESSIVE_GAINS.kp, 0)}, Ki = {br(AGGRESSIVE_GAINS.ki, 0)}), apenas demonstrativo

{md_table(["Cenário", "tr (s)", "ts (s)", "Mp (%)", "L_s desejado máx. (req.)", "Tempo saturado (%)"], windup_rows)}
"""
    out_doc.parent.mkdir(parents=True, exist_ok=True)
    out_doc.write_text(doc, encoding="utf-8")

    salvar_resultado(
        out_json, "PI",
        ganhos_texto=(f"Kp = {br(ADOPTED_GAINS.kp, 0)} req/pp; Ki = {br(ADOPTED_GAINS.ki, 1)} req/(pp·s) "
                      f"(Ti = {br(ADOPTED_GAINS.ti)} s)"),
        estavel=adopted["stable"], polos=list(adopted["poles"]), margens=margins,
        linear=s_lin, restrito=s_con,
        restrito_descricao=("PI discreto com Ts = 0,1 s; L_s saturado em [300, 1.200] e arredondado para "
                            "inteiro; integração condicional (anti-windup)"),
        extras={
            "ganhos": {"Kp": {"valor": ADOPTED_GAINS.kp, "unidade": "req/pp"},
                       "Ki": {"valor": ADOPTED_GAINS.ki, "unidade": "req/(pp·s)"},
                       "Ti": {"valor": ADOPTED_GAINS.ti, "unidade": "s"}},
            "funcao_transferencia": (f"C(s) = {br(ADOPTED_GAINS.kp, 0)} + {br(ADOPTED_GAINS.ki, 1)}/s = "
                                     f"({br(ADOPTED_GAINS.kp, 0)}s + {br(ADOPTED_GAINS.ki, 1)})/s"),
            "equacao_caracteristica": (f"6s³ + 5s² + {br(1 + 0.04 * ADOPTED_GAINS.kp, 2)}s + "
                                       f"{br(0.04 * ADOPTED_GAINS.ki, 3)} = 0"),
            "atende_linear": meets(s_lin, margins.phase_margin_deg),
            "atende_restrito": meets(s_con, margins.phase_margin_deg, linear=False),
        },
    )
    return {"lin": lin, "con": con, "s_lin": s_lin, "margins": margins, "windup": windup,
            "agg_lin": agg_lin["result"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Análise do controlador PI (itens 16–24)")
    parser.add_argument("--figures", type=Path, default=Path("figures/pi"))
    parser.add_argument("--doc", type=Path, default=Path("docs/controladores/pi_resultados.md"))
    parser.add_argument("--json", type=Path, default=Path("resultados/pi.json"))
    args = parser.parse_args()

    p = ModelParameters()
    t = make_time_grid(p)
    out = build_report(p, t, args.doc, args.json)
    figure_design_space(p, t, args.figures / "espaco_projeto_pi.png")
    figure_root_locus(p, args.figures / "lgr_pi.png")
    figure_bode(p, out["margins"], args.figures / "bode_pi.png")
    figure_response(p, out["lin"], out["con"], out["s_lin"], args.figures / "resposta_pi.png")
    figure_disturbance(p, out["lin"], out["con"], args.figures / "perturbacao_pi.png")
    figure_windup(p, t, out["windup"], out["agg_lin"], args.figures / "windup_pi.png")
    print(f"Tabelas: {args.doc}\nResultados: {args.json}\nFiguras: {args.figures}/")


if __name__ == "__main__":
    main()
