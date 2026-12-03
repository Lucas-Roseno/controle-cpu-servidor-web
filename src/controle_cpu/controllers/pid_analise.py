"""Análise completa do PID (itens 16–24) e exportação para a tabela do item 25.

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.controllers.pid_analise

Gera figuras em ``figures/pid/``, as tabelas em
``docs/controladores/pid_resultados.md`` e ``resultados/pid.json``.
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
from ..model import ModelParameters, make_time_grid, step_signal
from .pi import ADOPTED_GAINS as PI_GAINS
from .pi import DiscretePI
from .pi_analise import (AQUA, BLUE, INK, INK_2, MUTED, ORANGE, REQUIREMENTS, YELLOW, _save, _style,
                         _track_branches, br, br_poles, mark, md_table, meets)
from .pid import (ADOPTED_GAINS, DESIGN_HIGH_FREQ_GAIN, DESIGN_SIGMA, DESIGN_THIRD_POLE, DESIGN_ZETA,
                  DiscretePID, PIDGains, actuator_time_bound, filter_time_for_kick, ideal_pole_placement,
                  simular_adotado)

NOISE_STD_PP = 0.2  # ruído hipotético de medição, só para comparar a sensibilidade do comando
SWEEP_SIGMAS = (0.28, 0.29, 0.30, 0.31, 0.32, 0.35, 0.40, 0.50)


# --------------------------------------------------------------------------- avaliação

def summary_of(res: ClosedLoopResult, p: ModelParameters, final: float | None = None) -> dict:
    return performance_summary(res.time_s, res.measured_cpu_increment_pp, res.desired_increment_requests,
                               res.requested_increment_requests, p, final)


def routh_first_column(coefficients: np.ndarray) -> np.ndarray:
    """Primeira coluna de Routh (sem casos especiais), para conferir a estabilidade."""
    c = [float(v) for v in coefficients]
    rows = [c[0::2], c[1::2]]
    width = len(rows[0])
    rows = [r + [0.0] * (width - len(r)) for r in rows]
    while len(rows) < len(c):
        a, b = rows[-2], rows[-1]
        new = [(b[0] * a[j + 1] - a[0] * b[j + 1]) / b[0] for j in range(width - 1)] + [0.0]
        rows.append(new)
    return np.array([r[0] for r in rows])


def evaluate_linear(g: PIDGains, p: ModelParameters, t: np.ndarray) -> dict:
    poly = loop_polynomials(g.numerator, g.denominator, p)
    poles = np.roots(poly["char"])
    stable = bool(np.all(poles.real < 0))
    res = simulate_linear(t, g.numerator, g.denominator, p)
    return {"gains": g, "poles": poles, "stable": stable, "poly": poly, "result": res,
            "margins": stability_margins(poly["L_num"], poly["L_den"]) if stable else None,
            "summary": summary_of(res, p, p.reference_increment_pp if stable else None)}


def design_for_sigma(sigma: float, p: ModelParameters) -> PIDGains:
    """Família da varredura: polos ideais −σ ± jωd (ζ = 0,75) e −σ; filtro em 1/Tf = (8/3)σ.

    Para σ = 0,30 o filtro fica em −0,8 s⁻¹ (Tf = 1,25 s), igual ao projeto adotado.
    """
    kp, ki, kd = ideal_pole_placement(sigma, DESIGN_ZETA, sigma, p)
    return PIDGains(kp, ki, kd, 3 / (8 * sigma))


# --------------------------------------------------------------------------- figuras

def figure_design_space(p: ModelParameters, t: np.ndarray, rows: list[dict], path: Path) -> None:
    sig = np.array([r["sigma"] for r in rows])
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), layout="constrained")
    for ax in axes:
        _style(ax)
        ax.axvline(DESIGN_SIGMA, color=MUTED, ls="--", lw=1)
        ax.set_xlabel("σ dos polos ideais (s⁻¹)")
    a0, a1, a2 = axes
    a0.plot(sig, [r["gains"].kp for r in rows], color=BLUE, lw=2, marker="o", label="Kp (req/pp)")
    a0.plot(sig, [r["gains"].kd for r in rows], color=ORANGE, lw=2, marker="s", label="Kd (req·s/pp)")
    a0.plot(sig, [r["c_inf"] for r in rows], color=AQUA, lw=2, marker="^", label="C(∞) = Kp + Kd/Tf (req/pp)")
    a0.axhline(36, color=INK_2, ls=":", lw=1.3)
    a0.text(0.41, 42, "limite C(∞) ≤ 36 (u(0⁺) ≤ 900)", color=INK_2, fontsize=8.5)
    a0.set_title("Ganhos exigidos pela alocação", color=INK, loc="left", fontsize=11)
    a0.legend(frameon=False, fontsize=8.5)
    a1.plot(sig, [r["lin"]["limite_solicitado_max_req"] for r in rows], color=BLUE, lw=2, marker="o",
            label="Máximo")
    a1.plot(sig, [r["lin"]["limite_solicitado_min_req"] for r in rows], color=ORANGE, lw=2, marker="s",
            label="Mínimo")
    for level in (300, 1200):
        a1.axhline(level, color=INK_2, ls=":", lw=1.3)
    a1.axhspan(300, 1200, color="#e3f0e9", zorder=0, label="Faixa permitida 300–1.200")
    a1.set_title("Limite solicitado no modelo linear (req.)", color=INK, loc="left", fontsize=11)
    a1.legend(frameon=False, fontsize=8.5)
    a2.plot(sig, [r["lin"]["tempo_acomodacao_s"] for r in rows], color=BLUE, lw=2, marker="o",
            label="Linear, sem limites")
    a2.plot(sig, [r["con"]["tempo_acomodacao_s"] for r in rows], color=ORANGE, lw=2, marker="s",
            label="Com saturação e inteiro")
    a2.axhline(actuator_time_bound(0.98, p), color=INK, ls="-.", lw=1.3,
               label="Mínimo físico com u ≤ 900")
    a2.axhline(evaluate_linear_pi_ts(p, t), color=AQUA, ls="--", lw=1.3, label="PI adotado (linear)")
    a2.set_ylim(0, 16)
    a2.set_title("Acomodação de 2% (s)", color=INK, loc="left", fontsize=11)
    a2.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.suptitle("PID por alocação de polos (ζ = 0,75, p₃ = σ): acelerar exige ganhos que o atuador não comporta",
                 color=INK, fontsize=12)
    _save(fig, path)


def evaluate_linear_pi_ts(p: ModelParameters, t: np.ndarray) -> float:
    res = simulate_linear(t, PI_GAINS.numerator, PI_GAINS.denominator, p)
    return summary_of(res, p, p.reference_increment_pp)["tempo_acomodacao_s"]


def figure_actuator_bound(p: ModelParameters, t: np.ndarray, pid: ClosedLoopResult,
                          pi: ClosedLoopResult, path: Path) -> None:
    sel = t <= 20
    tt = t[sel]
    u_max = p.max_limit_requests - p.nominal_limit_requests
    bound = p.nominal_cpu_percent + p.gain_pp_per_request * u_max * (1 + 2 * np.exp(-tt / 2) - 3 * np.exp(-tt / 3))
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    _style(ax)
    ax.plot(tt, bound, color=INK, lw=2, ls="-.", label="Limite físico: u = 900 desde t = 0 (nenhum controlador passa disso)")
    ax.plot(tt, pi.measured_cpu_percent[sel], color=BLUE, lw=2, label="PI adotado (restrito)")
    ax.plot(tt, pid.measured_cpu_percent[sel], color=ORANGE, lw=2, ls="--", label="PID adotado (restrito)")
    ax.axhline(65, color=INK_2, ls=":", lw=1.3, label="Referência 65%")
    ax.axhspan(64.5, 65.5, color="#eeeeec", zorder=0)
    for frac, txt in ((0.9, "90%"), (0.98, "98%")):
        tb = actuator_time_bound(frac, p)
        level = 40 + 25 * frac
        ax.plot([tb], [level], "o", color=INK, ms=6)
        ax.annotate(f"{txt} só em t ≥ {br(tb)} s", (tb, level), xytext=(-150, 12 if frac > 0.95 else 4),
                    textcoords="offset points", color=INK, fontsize=9,
                    arrowprops={"arrowstyle": "->", "color": INK_2})
    ax.set_ylim(38, 72)
    ax.set_xlabel("Tempo (s)")
    ax.set_ylabel("Utilização da CPU (%)")
    ax.set_title("Limite de rapidez imposto pelo atuador (0 ≤ u ≤ 900)", color=INK, loc="left")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_root_locus(p: ModelParameters, adopted_poles: np.ndarray, path: Path) -> None:
    g = ADOPTED_GAINS
    den = np.polymul(g.denominator, p.denominator)
    num = np.polymul(g.numerator, p.numerator)
    lambdas = np.concatenate([[0.0], np.logspace(-3, 2.5, 1400)])
    branches = _track_branches(lambdas, lambda lam: np.roots(np.polyadd(den, lam * num)))
    fig, ax = plt.subplots(figsize=(8.6, 6.2), layout="constrained")
    _style(ax)
    for i in range(branches.shape[1]):
        ax.plot(branches[:, i].real, branches[:, i].imag, color=BLUE, lw=2,
                label="LGR (λ de 0 a ∞, proporções do PID fixas)" if i == 0 else None)
    open_poles = np.roots(den)
    zeros = np.roots(g.numerator)
    ax.plot(open_poles.real, open_poles.imag, "x", color=INK, ms=10, mew=2,
            label="Polos de malha aberta: 0, −1/3, −1/2, −1/Tf")
    ax.plot(zeros.real, zeros.imag, "o", mfc="white", mec=INK, ms=9, mew=2,
            label=f"Zeros do PID: {br_poles(np.sort(zeros)[::-1], 3)}")
    ax.plot(adopted_poles.real, adopted_poles.imag, "s", color=ORANGE, ms=9, mec="white", mew=1.5,
            label="Polos adotados (λ = 1)")
    for pole in adopted_poles:
        if pole.imag >= -1e-9:
            txt = br(pole.real, 3) + (f" ± j{br(pole.imag, 3)}" if pole.imag > 1e-9 else "")
            left = pole.real < -0.4
            ax.annotate(txt, (pole.real, pole.imag), xytext=(-95 if left else 10, 12 if left else -24),
                        textcoords="offset points", color=INK, fontsize=9)
    centroid = (open_poles.real.sum() - zeros.real.sum()) / 2
    ax.axvline(centroid, color=YELLOW, lw=1.2, ls="-.", label=f"Assíntotas ±90°, Re = {br(centroid, 3)}")
    ax.set_xlim(-1.0, 0.08)
    ax.set_ylim(-1.0, 1.0)
    ax.set_xlabel("Re(s) (s⁻¹)")
    ax.set_ylabel("Im(s) (rad/s)")
    ax.set_title("LGR do sistema compensado com PID filtrado", color=INK, loc="left")
    ax.legend(loc="lower left", fontsize=8.5, frameon=False)
    _save(fig, path)


def figure_bode(p: ModelParameters, margins, path: Path) -> None:
    g = ADOPTED_GAINS
    poly = loop_polynomials(g.numerator, g.denominator, p)
    w = np.logspace(-3, 1.5, 800)
    resp = np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w)
    fig, (am, ap) = plt.subplots(2, 1, figsize=(8.6, 6.4), sharex=True, layout="constrained")
    for ax in (am, ap):
        _style(ax)
        ax.set_xscale("log")
        ax.axvline(margins.gain_crossover_rad_s, color=MUTED, ls="--", lw=1)
    am.semilogx(w, 20 * np.log10(np.abs(resp)), color=BLUE, lw=2)
    am.axhline(0, color=INK_2, ls=":", lw=1.2)
    am.set_ylabel("|L(jω)| (dB)")
    am.set_title(f"Bode de L(s) = C(s)G(s), PID com Kp = {br(g.kp, 0)}, Ki = {br(g.ki, 1)}, "
                 f"Kd = {br(g.kd, 0)}, Tf = {br(g.tf)} s", color=INK, loc="left")
    am.annotate(f"ωc = {br(margins.gain_crossover_rad_s, 3)} rad/s", (margins.gain_crossover_rad_s, 0),
                xytext=(12, 18), textcoords="offset points", color=INK, fontsize=9)
    phase = np.degrees(np.unwrap(np.angle(resp)))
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


def figure_response(p: ModelParameters, lin: ClosedLoopResult, con: ClosedLoopResult, s_lin: dict,
                    path: Path) -> None:
    t = lin.time_s
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10, 7.2), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
        ax.axvline(p.disturbance_start_s, color=MUTED, ls="--", lw=1)
    ac.axhspan(64.5, 65.5, color="#eeeeec", zorder=0)
    ac.plot(t, lin.measured_cpu_percent, color=BLUE, lw=2, label="Linear, sem restrições")
    ac.plot(t, con.measured_cpu_percent, color=ORANGE, lw=2, ls="--",
            label="Discreto (Ts = 0,1 s), saturação 300–1200 e limite inteiro")
    ac.axhline(65, color=INK_2, ls=":", lw=1.4, label="Referência 65% (Δ = 25 pp)")
    ac.annotate(f"tr = {br(s_lin['tempo_subida_s'])} s\nts = {br(s_lin['tempo_acomodacao_s'])} s\n"
                f"Mp = {br(s_lin['sobressinal_pct'])}%", xy=(18, 50), color=INK, fontsize=9.5)
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_ylim(38, 76)
    ac.set_title("Resposta do PID: referência de 40% → 65% e perturbação de +8 pp", color=INK, loc="left")
    ac.legend(loc="lower right", frameon=False, fontsize=9)
    al.plot(t, lin.requested_limit_requests, color=BLUE, lw=2, label="Limite solicitado (linear)")
    al.step(t, con.requested_limit_requests, where="post", color=ORANGE, lw=1.6, ls="--",
            label="Limite solicitado aplicado (inteiro)")
    al.plot(t, lin.admitted_limit_requests, color=AQUA, lw=2, label="Limite efetivo L_ef = 300 + x")
    for level in (p.min_limit_requests, p.max_limit_requests):
        al.axhline(level, color=INK_2, ls=":", lw=1.2)
    al.set_ylabel("Requisições concorrentes")
    al.set_xlabel("Tempo (s)")
    al.set_ylim(250, 1250)
    al.legend(loc="center right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_disturbance(p: ModelParameters, lin: ClosedLoopResult, con: ClosedLoopResult,
                       pi_con: ClosedLoopResult, path: Path) -> None:
    t = lin.time_s
    sel = (t >= 40) & (t <= 75)
    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    _style(ax)
    ax.axhspan(64.5, 65.5, color="#eeeeec", zorder=0, label="Faixa 65 ± 0,5%")
    ax.plot(t[sel], pi_con.measured_cpu_percent[sel], color=AQUA, lw=2, label="PI adotado (restrito)")
    ax.plot(t[sel], lin.measured_cpu_percent[sel], color=BLUE, lw=2, label="PID linear")
    ax.plot(t[sel], con.measured_cpu_percent[sel], color=ORANGE, lw=2, ls="--", label="PID restrito")
    ax.axhline(65, color=INK_2, ls=":", lw=1.4)
    ax.axvline(45, color=MUTED, ls="--", lw=1)
    ax.set_xlabel("Tempo (s)")
    ax.set_ylabel("Utilização da CPU (%)")
    ax.set_title("Rejeição da perturbação de +8 pp na saída (t ≥ 45 s)", color=INK, loc="left")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_windup(p: ModelParameters, t: np.ndarray, aw: ClosedLoopResult, no_aw: ClosedLoopResult,
                  reference: np.ndarray, path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True, layout="constrained")
    for ax in (ax1, ax2):
        _style(ax)
        ax.axvline(30, color=MUTED, ls=":", lw=1)
    for run, label, color in ((aw, "Integração condicional", BLUE), (no_aw, "Sem anti-windup", ORANGE)):
        ax1.plot(t, run.measured_cpu_percent, label=label, color=color, lw=2)
        ax2.plot(t, run.desired_increment_requests + 300, label=f"Desejado: {label.lower()}", color=color, lw=2)
    ax1.plot(t, 40 + reference, color=INK_2, ls="--", label="Referência de estresse (80% até 30 s, depois 65%)")
    ax2.axhline(1200, color=INK_2, ls=":", lw=1.2, label="Limite aplicado máximo")
    ax1.set(ylabel="CPU medida (%)")
    ax1.set_title("Ensaio adicional de windup do PID (fora das metas oficiais)", color=INK, loc="left")
    ax2.set(xlabel="Tempo (s)", ylabel="Limite desejado (req.)")
    ax1.legend(frameon=False, fontsize=9, loc="lower right")
    ax2.legend(frameon=False, fontsize=9, loc="upper right")
    _save(fig, path)


# --------------------------------------------------------------------------- relatório

def build(p: ModelParameters, t: np.ndarray, figures: Path, out_doc: Path, out_json: Path) -> None:
    g = ADOPTED_GAINS
    kp_x, ki_x, kd_x = ideal_pole_placement(DESIGN_SIGMA, DESIGN_ZETA, DESIGN_THIRD_POLE, p)
    tf_x = filter_time_for_kick(kp_x, kd_x, DESIGN_HIGH_FREQ_GAIN)
    wn = DESIGN_SIGMA / DESIGN_ZETA
    ideal_char = np.polymul([1, DESIGN_THIRD_POLE], [1, 2 * DESIGN_SIGMA, wn**2])
    ideal_poles = np.roots(ideal_char)
    c_inf = g.kp + g.kd / g.tf
    n_ratio = g.kd / (g.kp * g.tf)
    max_lead = math.degrees(math.asin(n_ratio / (n_ratio + 2)))

    adopted = evaluate_linear(g, p, t)
    lin, s_lin, margins, poles = adopted["result"], adopted["summary"], adopted["margins"], adopted["poles"]
    poles = poles[np.lexsort((poles.imag, poles.real))]
    linear_run, con = simular_adotado(t, p)
    s_con = summary_of(con, p)
    con_real = simulate_constrained(t, DiscretePID(g), p, saturate=True, integer_limit=False)
    s_con_real = summary_of(con_real, p)
    rounding_effect = float(np.max(np.abs(con.measured_cpu_increment_pp - con_real.measured_cpu_increment_pp)))
    rf = routh_first_column(adopted["poly"]["char"])
    zeros = np.roots(g.numerator)

    pi_lin = simulate_linear(t, PI_GAINS.numerator, PI_GAINS.denominator, p)
    pi_con = simulate_constrained(t, DiscretePI(PI_GAINS), p)
    s_pi_lin, s_pi_con = summary_of(pi_lin, p, 25.0), summary_of(pi_con, p)
    pi_poly = loop_polynomials(PI_GAINS.numerator, PI_GAINS.denominator, p)
    pi_margins = stability_margins(pi_poly["L_num"], pi_poly["L_den"])

    # Varredura de σ: mesma regra de projeto, polos cada vez mais rápidos.
    sweep = []
    for sigma in SWEEP_SIGMAS:
        gs = design_for_sigma(sigma, p)
        ev = evaluate_linear(gs, p, t)
        rc = simulate_constrained(t, DiscretePID(gs), p)
        sweep.append({"sigma": sigma, "gains": gs, "c_inf": gs.kp + gs.kd / gs.tf, "lin": ev["summary"],
                      "con": summary_of(rc, p), "margins": ev["margins"]})
    sweep_rows = []
    for r in sweep:
        gs, sl, sc = r["gains"], r["lin"], r["con"]
        ok = meets(sl, r["margins"].phase_margin_deg if r["margins"] else None)
        sweep_rows.append([br(r["sigma"]), br(gs.kp, 1), br(gs.ki, 2), br(gs.kd, 1), br(gs.tf), br(r["c_inf"], 1),
                           f"{br(sl['limite_solicitado_min_req'], 0)} / {br(sl['limite_solicitado_max_req'], 0)}",
                           br(sl["tempo_acomodacao_s"]), br(sl["sobressinal_pct"]),
                           br(sc["tempo_acomodacao_s"]), br(sc["sobressinal_pct"]),
                           "sim" if all(ok.values()) else "**não** (" + ", ".join(k[0] for k, v in ok.items() if not v) + ")"])

    # Robustez com ganhos fixos (comparação PI × PID).
    robust_rows = []
    for name, field, factor in [("Nominal", None, 1.0), ("k −20%", "gain_pp_per_request", 0.8),
                                ("k +20%", "gain_pp_per_request", 1.2), ("τ₁ −20%", "admission_time_s", 0.8),
                                ("τ₁ +20%", "admission_time_s", 1.2), ("τ₂ −20%", "cpu_time_s", 0.8),
                                ("τ₂ +20%", "cpu_time_s", 1.2)]:
        pv = p if field is None else replace(p, **{field: getattr(p, field) * factor})
        ev = evaluate_linear(g, pv, t)
        pil = summary_of(simulate_linear(t, PI_GAINS.numerator, PI_GAINS.denominator, pv), pv, 25.0)
        robust_rows.append([name, br(ev["summary"]["tempo_acomodacao_s"]), br(ev["summary"]["sobressinal_pct"]),
                            br(ev["margins"].phase_margin_deg, 1), br(pil["tempo_acomodacao_s"]),
                            br(pil["sobressinal_pct"])])
    worst = {"pid_ts": [], "pid_mp": [], "pid_pm": [], "pi_ts": [], "pi_mp": []}
    for fk, f1, f2 in itertools.product((0.8, 1.2), repeat=3):
        pv = replace(p, gain_pp_per_request=p.gain_pp_per_request * fk,
                     admission_time_s=p.admission_time_s * f1, cpu_time_s=p.cpu_time_s * f2)
        ev = evaluate_linear(g, pv, t)
        pil = summary_of(simulate_linear(t, PI_GAINS.numerator, PI_GAINS.denominator, pv), pv, 25.0)
        worst["pid_ts"].append(ev["summary"]["tempo_acomodacao_s"])
        worst["pid_mp"].append(ev["summary"]["sobressinal_pct"])
        worst["pid_pm"].append(ev["margins"].phase_margin_deg)
        worst["pi_ts"].append(pil["tempo_acomodacao_s"])
        worst["pi_mp"].append(pil["sobressinal_pct"])
    robust_rows.append(["Pior dos 8 cantos (±20% simultâneos)", br(max(worst["pid_ts"])), br(max(worst["pid_mp"])),
                        br(min(worst["pid_pm"]), 1), br(max(worst["pi_ts"])), br(max(worst["pi_mp"]))])

    # Período de atualização (sem saturação nem arredondamento).
    disc_rows = []
    for ts in (0.1, 0.5, 1.0, 2.0):
        res = simulate_constrained(t, DiscretePID(g), p, saturate=False, integer_limit=False, update_period_s=ts)
        s = summary_of(res, p)
        disc_rows.append([br(ts, 1), br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]),
                          br(s["sobressinal_pct"]), br(s["recuperacao_perturbacao_s"])])

    # Sensibilidade ao ruído de medição: desvio-padrão do limite solicitado entre 20 e 45 s.
    rng = np.random.default_rng(2026)
    noise = rng.normal(0.0, NOISE_STD_PP, t.size)
    d_noisy = step_signal(t, p.disturbance_pp, p.disturbance_start_s) + noise
    window = (t >= 20) & (t < 45)
    noise_rows = []
    for label, ctrl, gain_hf in (("PI adotado", DiscretePI(PI_GAINS), PI_GAINS.kp),
                                 ("PID adotado", DiscretePID(g), c_inf)):
        res = simulate_constrained(t, ctrl, p, disturbance_pp=d_noisy, saturate=True, integer_limit=False)
        noise_rows.append([label, br(gain_hf, 1), br(float(np.std(res.requested_limit_requests[window])), 1)])

    # Ensaio de windup (referência inalcançável de 80% por 30 s).
    stress_reference = np.where(t < 30, 40.0, 25.0)
    aw = simulate_constrained(t, DiscretePID(g, "conditional"), p, reference_pp=stress_reference)
    no_aw = simulate_constrained(t, DiscretePID(g, "none"), p, reference_pp=stress_reference)
    at_35 = int(np.searchsorted(t, 35.0))

    def back_in_band(run: ClosedLoopResult) -> float:
        """Tempo após 30 s até a CPU entrar em definitivo na faixa 65 ± 0,5% (antes de 45 s)."""
        sel = (t >= 30) & (t < p.disturbance_start_s)
        outside = np.abs(run.measured_cpu_percent[sel] - 65) > 0.5
        if outside[-1]:
            return math.nan
        last = np.nonzero(outside)[0]
        return float(t[sel][last[-1] + 1] - 30) if last.size else 0.0

    windup_rows = [[label, br(float(run.desired_increment_requests.max() + 300), 0),
                    br(float(run.measured_cpu_percent[at_35]), 2),
                     "não volta antes de 45 s" if math.isnan(back_in_band(run)) else br(back_in_band(run))]
                   for label, run in (("Integração condicional", aw), ("Sem anti-windup", no_aw))]

    # Figuras.
    figure_design_space(p, t, sweep, figures / "espaco_projeto_pid.png")
    figure_actuator_bound(p, t, con, pi_con, figures / "limite_atuador_pid.png")
    figure_root_locus(p, poles, figures / "lgr_pid.png")
    figure_bode(p, margins, figures / "bode_pid.png")
    figure_response(p, lin, con, s_lin, figures / "resposta_pid.png")
    figure_disturbance(p, lin, con, pi_con, figures / "perturbacao_pid.png")
    figure_windup(p, t, aw, no_aw, stress_reference, figures / "windup_pid.png")

    head_main = ["Cenário", "tr (s)", "ts (s)", "Mp (%)", "Erro antes de 45 s (pp)", "Pico após 45 s (pp)",
                 "Recuperação (s)", "Erro em 90 s (pp)", "L_s máx/mín (req.)", "Saturou?"]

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
    cmp_rows = [
        ["PI (Kp = 24, Ki = 6,4)", br(s_pi_lin["tempo_subida_s"]), br(s_pi_lin["tempo_acomodacao_s"]),
         br(s_pi_lin["sobressinal_pct"]), br(s_pi_con["tempo_acomodacao_s"]), br(s_pi_con["sobressinal_pct"]),
         br(s_pi_con["recuperacao_perturbacao_s"]), br(pi_margins.phase_margin_deg, 1),
         br(s_pi_con["limite_aplicado_max_req"], 0)],
        ["PID adotado", br(s_lin["tempo_subida_s"]), br(s_lin["tempo_acomodacao_s"]), br(s_lin["sobressinal_pct"]),
         br(s_con["tempo_acomodacao_s"]), br(s_con["sobressinal_pct"]), br(s_con["recuperacao_perturbacao_s"]),
         br(margins.phase_margin_deg, 1), br(s_con["limite_aplicado_max_req"], 0)],
    ]

    def poly_txt(c: np.ndarray, nd: int = 4) -> str:
        n = len(c) - 1
        terms = []
        for i, v in enumerate(c):
            k = n - i
            power = "" if k == 0 else ("s" if k == 1 else f"s{'²³⁴'[k - 2]}")
            terms.append(f"{br(float(v), nd)}{power}")
        return " + ".join(terms)

    doc = f"""# PID — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pid_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pid.md](pid.md).

## Projeto adotado

- Polos ideais desejados: `{br_poles(ideal_poles, 4)}` s⁻¹ (σ = {br(DESIGN_SIGMA)}, ζ = {br(DESIGN_ZETA)}, ωₙ = {br(wn, 4)} rad/s, p₃ = {br(DESIGN_THIRD_POLE)}).
- Alocação exata do PID ideal: `Kp = {br(kp_x, 4)} req/pp`, `Ki = {br(ki_x, 4)} req/(pp·s)`, `Kd = {br(kd_x, 4)} req·s/pp`.
- Filtro escolhido para `C(∞) = Kp + Kd/Tf = {br(DESIGN_HIGH_FREQ_GAIN, 0)} req/pp`: `Tf = {br(tf_x, 4)} s` (polo do filtro em `{br(-1 / tf_x, 3)} s⁻¹`).
- Ganhos adotados: `Kp = {br(g.kp, 1)}`, `Ki = {br(g.ki, 2)}`, `Kd = {br(g.kd, 1)}`, `Tf = {br(g.tf)} s`; `N = Kd/(Kp·Tf) = {br(n_ratio, 4)}`; avanço de fase máximo da parte PD: `arcsen(N/(N+2)) = {br(max_lead, 1)}°`.
- `C(s) = ({poly_txt(g.numerator, 2)})/({poly_txt(g.denominator, 2)})`; zeros do PID em `{br_poles(np.sort(zeros)[::-1], 4)}` s⁻¹.
- Equação característica filtrada: `{poly_txt(adopted["poly"]["char"])} = 0`.
- Polos de malha fechada (filtrado): `{br_poles(poles, 4)}` s⁻¹.
- Primeira coluna de Routh: `{", ".join(br(float(v), 4) for v in rf)}` (todos positivos ⇒ estável).
- Margens: MG = {br(margins.gain_margin_db)} dB, MF = {br(margins.phase_margin_deg, 2)}° em ωc = {br(margins.gain_crossover_rad_s, 4)} rad/s.

## Desempenho do PID adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PID discreto com Ts = 0,1 s (integral por Euler progressivo,
derivada filtrada por Euler regressivo), saturação de `L_s` em [300, 1.200], arredondamento e integração condicional.

{md_table(head_main, [main_row("Linear", s_lin, True), main_row("Restrito (saturação + inteiro)", s_con, False),
                      main_row("Restrito, sem arredondamento", s_con_real, False)])}

Escala absoluta: CPU final `65%`; pico de `{br(s_lin["cpu_max_pct"], 2)}%` no instante da perturbação.
Efeito isolado do limite inteiro: desvio máximo de `{br(rounding_effect, 3)} pp`.

### Atendimento aos requisitos (linear / restrito)

{md_table(["Requisito", "Valor (linear / restrito)", "Linear", "Restrito"], req_rows)}

## Comparação direta com o PI adotado

{md_table(["Controlador", "tr lin. (s)", "ts lin. (s)", "Mp lin. (%)", "ts restr. (s)", "Mp restr. (%)",
           "Recuperação restr. (s)", "MF (°)", "L_s máx aplicado"], cmp_rows)}

## Limite imposto pelo atuador (qualquer controlador)

Com `0 ≤ u ≤ 900`, a resposta impulsiva não negativa de `G` dá `y(t) ≤ 36[1 + 2e^(−t/2) − 3e^(−t/3)]` pp.
A CPU só pode atingir 10%, 90% e 98% da variação de 25 pp a partir de
`t = {br(actuator_time_bound(0.1, p))} s`, `{br(actuator_time_bound(0.9, p))} s` e `{br(actuator_time_bound(0.98, p))} s`.
Logo, nenhum controlador causal leva a CPU à faixa de 2% em torno de 65% antes de `{br(actuator_time_bound(0.98, p))} s`.

## Varredura: polos ideais mais rápidos (ζ = 0,75, p₃ = σ, polo do filtro em (8/3)σ)

{md_table(["σ (s⁻¹)", "Kp", "Ki", "Kd", "Tf (s)", "C(∞)", "L_s mín/máx linear", "ts lin. (s)", "Mp lin. (%)",
           "ts restr. (s)", "Mp restr. (%)", "Atende a–f (linear)?"], sweep_rows)}

## Robustez a erros de modelo (ganhos fixos, linear)

{md_table(["Planta", "ts PID (s)", "Mp PID (%)", "MF PID (°)", "ts PI (s)", "Mp PI (%)"], robust_rows)}

## Período de atualização do controlador (sem saturação nem arredondamento)

{md_table(["Ts (s)", "tr (s)", "ts (s)", "Mp (%)", "Recuperação (s)"], disc_rows)}

## Sensibilidade a ruído de medição (hipotético, σ = {br(NOISE_STD_PP, 1)} pp, Ts = 0,1 s)

{md_table(["Controlador", "Ganho de alta frequência (req/pp)", "Desvio-padrão de L_s em 20–45 s (req.)"], noise_rows)}

## Ensaio de windup: referência de 80% até 30 s e 65% depois

{md_table(["Anti-windup", "L_s desejado máx. (req.)", "CPU em t = 35 s (%)", "Volta a 65 ± 0,5% após 30 s em (s)"], windup_rows)}
"""
    out_doc.parent.mkdir(parents=True, exist_ok=True)
    out_doc.write_text(doc, encoding="utf-8")

    salvar_resultado(
        out_json, "PID",
        f"Kp = {br(g.kp, 0)} req/pp; Ki = {br(g.ki, 1)} req/(pp·s); Kd = {br(g.kd, 0)} req·s/pp; Tf = {br(g.tf)} s",
        adopted["stable"], list(poles), margins, s_lin, s_con,
        "PID discreto, Ts = 0,1 s; derivada filtrada por Euler regressivo, integração condicional anti-windup; "
        "L_s saturado em [300, 1.200] e arredondado para inteiro.",
        {"filtro_derivativo_s": g.tf, "ganho_alta_frequencia_req_pp": c_inf,
         "polos_ideais": [[float(z.real), float(z.imag)] for z in ideal_poles],
         "atende_linear": ok_lin, "atende_restrito": ok_con},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Análise do controlador PID (itens 16–24)")
    parser.add_argument("--figures", type=Path, default=Path("figures/pid"))
    parser.add_argument("--json", type=Path, default=Path("resultados/pid.json"))
    parser.add_argument("--doc", type=Path, default=Path("docs/controladores/pid_resultados.md"))
    args = parser.parse_args()
    p = ModelParameters()
    build(p, make_time_grid(p), args.figures, args.doc, args.json)
    print(f"Tabelas: {args.doc}\nResultados: {args.json}\nFiguras: {args.figures}/")


if __name__ == "__main__":
    main()
