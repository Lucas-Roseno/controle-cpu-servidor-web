"""Análise completa do P (itens 6–24) e exportação para a tabela do item 25.

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.controllers.p_analise

Gera figuras em ``figures/p/``, as tabelas numéricas em
``docs/controladores/p_resultados.md`` e ``resultados/p.json``.

Os utilitários de formatação, estilo de figura e rastreio de ramos do LGR vêm de
``pi_analise`` (mesmo padrão visual e mesmas convenções do PI e do PD).
"""

from __future__ import annotations

import argparse
import math
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ..comparacao import salvar_resultado
from ..malha_fechada import (ClosedLoopResult, loop_polynomials,
                             simulate_constrained, simulate_linear)
from ..metricas import performance_summary, stability_margins
from ..model import ModelParameters, make_time_grid, simulate_open_loop, step_signal
from .p import (
    ADOPTED_GAINS,
    CANDIDATE_GAINS,
    DiscreteP,
    PGains,
    characteristic_polynomial,
    closed_loop_poles,
    damping_ratio,
    dc_gain,
    is_stable,
    kp_critical_damping,
    kp_for_overshoot,
    kp_for_steady_state_error,
    max_kp_without_initial_saturation,
    natural_frequency,
    routh_first_column,
    steady_state_error_pp,
)
from .pi_analise import (AQUA, BLUE, INK, INK_2, MUTED, ORANGE, REQUIREMENTS, YELLOW,
                         _save, _style, _track_branches, br, br_poles, md_table, mark, meets)


# --------------------------------------------------------------------------- avaliação

def evaluate_linear(g: PGains, p: ModelParameters, t: np.ndarray) -> dict:
    poly = loop_polynomials(g.numerator, g.denominator, p)
    stable = is_stable(g, p)
    margins = stability_margins(poly["L_num"], poly["L_den"]) if stable else None
    res = simulate_linear(t, g.numerator, g.denominator, p)
    final = p.reference_increment_pp * dc_gain(g, p) if stable else None
    summary = performance_summary(t, res.measured_cpu_increment_pp, res.desired_increment_requests,
                                  res.requested_increment_requests, p, final)
    return {"gains": g, "poles": closed_loop_poles(g, p), "stable": stable,
            "margins": margins, "summary": summary, "result": res}


def constrained_summary(res: ClosedLoopResult, p: ModelParameters) -> dict:
    return performance_summary(res.time_s, res.measured_cpu_increment_pp, res.desired_increment_requests,
                               res.requested_increment_requests, p)


# --------------------------------------------------------------------------- figuras

def figure_design_space(p: ModelParameters, t: np.ndarray, path: Path) -> None:
    kps = np.linspace(0.5, 120.0, 240)
    panels = [("erro_regime_pp", "Erro em regime (pp)", REQUIREMENTS["ess"]),
              ("tempo_subida_s", "Tempo de subida (s)", REQUIREMENTS["tr"]),
              ("tempo_acomodacao_s", "Tempo de acomodação 2% (s)", REQUIREMENTS["ts"]),
              ("sobressinal_pct", "Sobressinal (%)", REQUIREMENTS["os"]),
              ("limite_solicitado_max_req", "Limite máximo solicitado (req.)", REQUIREMENTS["lmax"]),
              ("limite_solicitado_min_req", "Limite mínimo solicitado (req.)", REQUIREMENTS["lmin"])]
    curves = {key: [] for key, _, _ in panels}
    for kp in kps:
        s = evaluate_linear(PGains(kp), p, t)["summary"]
        for key in curves:
            curves[key].append(s[key])
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 6.8), layout="constrained")
    for ax, (key, title, limit) in zip(axes.flat, panels):
        _style(ax)
        ax.plot(kps, curves[key], color=BLUE, lw=2)
        ax.axhline(limit, color=INK_2, ls=":", lw=1.4)
        ax.axvline(ADOPTED_GAINS.kp, color=MUTED, ls="--", lw=1)
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        ax.set_xlabel("Kp (req/pp)")
    kp_mp = kp_for_overshoot(10.0, p)
    kp_err = kp_for_steady_state_error(1.0, p)
    kp_u = max_kp_without_initial_saturation(p)
    axes[0, 3 - 3].annotate(f"e∞ = 1 pp em Kp = {br(kp_err, 0)}\n(fora do eixo)",
                             xy=(80, 1), xytext=(55, 6), color=INK_2, fontsize=9,
                             arrowprops={"arrowstyle": "->", "color": INK_2})
    axes[0, 3 - 3].set_ylim(0, 24)
    axes[1, 2].set_ylim(0, 25)
    axes[0, 2].annotate(f"Mp = 10% em Kp = {br(kp_mp, 1)}",
                        xy=(kp_mp, 10), xytext=(kp_mp + 8, 18), color=INK_2, fontsize=9,
                        arrowprops={"arrowstyle": "->", "color": INK_2})
    axes[1, 1].annotate(f"L_s = 1.200 em Kp = {br(kp_u, 0)}",
                        xy=(kp_u, 1200), xytext=(kp_u + 10, 1700), color=INK_2, fontsize=9,
                        arrowprops={"arrowstyle": "->", "color": INK_2})
    axes[1, 1].set_ylim(250, 3600)
    axes[0, 0].text(ADOPTED_GAINS.kp + 1.5, 18, "adotado\nKp = 20", color=INK_2, fontsize=9)
    fig.suptitle("Espaço de projeto do P: linhas pontilhadas = requisitos (requisitos d e f disjuntos)",
                 color=INK, fontsize=12)
    _save(fig, path)


def figure_root_locus(p: ModelParameters, path: Path) -> None:
    """LGR em função de Kp. Como o sistema é de 2ª ordem, os dois ramos partem dos polos
    da planta e, para Kp > Kp_crit, assumem partes reais iguais a −a₁/(2a₂) = −5/12."""
    kps = np.concatenate([[1e-6], np.logspace(-3, 3.5, 2000)])
    branches = _track_branches(kps, lambda kp: closed_loop_poles(PGains(kp), p))
    fig, ax = plt.subplots(figsize=(8.6, 6.2), layout="constrained")
    _style(ax)
    zeta_min = -math.log(0.10) / math.sqrt(math.pi**2 + math.log(0.10) ** 2)
    sigma_min = 4 / REQUIREMENTS["ts"]
    height, slope = 4.0, math.tan(math.acos(zeta_min))
    xs = np.array([-sigma_min, -0.9])
    ax.fill_between(xs, -np.minimum(slope * -xs, height), np.minimum(slope * -xs, height),
                    color="#d6e6f8", zorder=0, label="Região desejada (ζ ≥ 0,59 e σ ≥ 4/18)")
    for sign in (1, -1):
        ax.plot([0, -height / slope], [0, sign * height], color=MUTED, lw=1, ls="--")
    ax.axvline(-sigma_min, color=MUTED, lw=1, ls="--")
    for i in range(branches.shape[1]):
        ax.plot(branches[:, i].real, branches[:, i].imag, color=BLUE, lw=2,
                label="LGR (Kp de 0 a ∞)" if i == 0 else None)
    open_poles = np.array([-1 / p.admission_time_s, -1 / p.cpu_time_s])
    ax.plot(open_poles, np.zeros(2), "x", color=INK, ms=11, mew=2, zorder=5, label="Polos de malha aberta")
    sep = -2.5 / 6.0
    ax.plot([sep], [0], "o", mfc="white", mec=INK, ms=8, mew=2, zorder=6,
            label=f"Ponto de separação em {br(sep, 3)}")
    ax.axvline(sep, color=YELLOW, lw=1.2, ls="-.", label=f"Assíntota Re = {br(sep, 3)}")
    highlights = [(1.0, "Kp = 1 (dois polos reais)"),
                  (kp_critical_damping(p), f"Kp = {br(kp_critical_damping(p), 3)} (ζ = 1)"),
                  (ADOPTED_GAINS.kp, "Kp = 20 (adotado)"),
                  (49.0, "Kp = 49 (Mp ≈ 10%)")]
    markers = ("D", "s", "^", "P")
    colors = (AQUA, ORANGE, "#d13d52", YELLOW)
    for (kp, label), mk, color in zip(highlights, markers, colors):
        poles = closed_loop_poles(PGains(kp), p)
        ax.plot(poles.real, poles.imag, mk, color=color, ms=9, mec="white", mew=1.4,
                zorder=4, label=label)
    ax.set_xlim(-0.75, 0.05)
    ax.set_ylim(-3.2, 3.2)
    ax.set_xlabel("Re(s) (s⁻¹)")
    ax.set_ylabel("Im(s) (rad/s)")
    ax.set_title("LGR do sistema compensado com P", color=INK, loc="left")
    ax.legend(loc="upper left", fontsize=8.5, frameon=False)
    _save(fig, path)


def figure_bode(p: ModelParameters, margins, path: Path) -> None:
    g = ADOPTED_GAINS
    poly = loop_polynomials(g.numerator, g.denominator, p)
    w = np.logspace(-3, 1.8, 900)
    resp = np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w)
    mag = 20 * np.log10(np.abs(resp))
    phase = np.degrees(np.unwrap(np.angle(resp)))
    fig, (am, ap) = plt.subplots(2, 1, figsize=(8.6, 6.4), sharex=True, layout="constrained")
    for ax in (am, ap):
        _style(ax)
        ax.set_xscale("log")
    am.semilogx(w, mag, color=BLUE, lw=2)
    am.axhline(0, color=INK_2, ls=":", lw=1.2)
    am.set_ylabel("|L(jω)| (dB)")
    am.set_title("Bode de L(s) = C(s)G(s), P com Kp = 20", color=INK, loc="left")
    if math.isfinite(margins.gain_crossover_rad_s):
        am.annotate(f"ωc = {br(margins.gain_crossover_rad_s, 3)} rad/s",
                    (margins.gain_crossover_rad_s, 0), xytext=(14, 18), textcoords="offset points",
                    color=INK, fontsize=9)
        am.axvline(margins.gain_crossover_rad_s, color=MUTED, ls="--", lw=1)
    ap.semilogx(w, phase, color=BLUE, lw=2)
    ap.axhline(-180, color=INK_2, ls=":", lw=1.2)
    if math.isfinite(margins.phase_margin_deg):
        phase_c = -180 + margins.phase_margin_deg
        ap.annotate("", xy=(margins.gain_crossover_rad_s, -180),
                    xytext=(margins.gain_crossover_rad_s, phase_c),
                    arrowprops={"arrowstyle": "<->", "color": ORANGE, "lw": 1.6})
        ap.text(margins.gain_crossover_rad_s * 1.2, (phase_c - 180) / 2,
                f"MF = {br(margins.phase_margin_deg, 1)}°", color=INK, fontsize=10)
    ap.text(1.2e-3, -172, "∠L = −arctan(2ω) − arctan(3ω) > −180° ⇒ MG = ∞", color=INK_2, fontsize=9)
    ap.set_ylim(-200, 10)
    ap.set_ylabel("Fase (°)")
    ap.set_xlabel("ω (rad/s)")
    _save(fig, path)


def figure_response(p: ModelParameters, lin: ClosedLoopResult, con: ClosedLoopResult,
                    lin_summary: dict, path: Path) -> None:
    t = lin.time_s
    final_cpu = p.nominal_cpu_percent + lin_summary["valor_final_pp"]
    fig, (ac, al) = plt.subplots(2, 1, figsize=(10, 7.2), sharex=True, layout="constrained")
    for ax in (ac, al):
        _style(ax)
        ax.axvline(p.disturbance_start_s, color=MUTED, ls="--", lw=1)
    ac.plot(t, lin.measured_cpu_percent, color=BLUE, lw=2, label="Linear, sem restrições")
    ac.plot(t, con.measured_cpu_percent, color=ORANGE, lw=2, ls="--",
            label="Restrito (Ts = 0,1 s, 300–1.200, inteiro)")
    ac.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65% (Δ = 25 pp)")
    ac.annotate("", xy=(25, p.target_cpu_percent), xytext=(25, final_cpu),
                arrowprops={"arrowstyle": "<->", "color": INK, "lw": 1.4})
    ac.text(26, (p.target_cpu_percent + final_cpu) / 2 - 1.2,
            f"erro de regime\n{br(lin_summary['erro_regime_pp'])} pp (requisito: 1 pp)", color=INK, fontsize=9.5)
    ac.annotate(f"tr = {br(lin_summary['tempo_subida_s'])} s\nts = {br(lin_summary['tempo_acomodacao_s'])} s\n"
                f"Mp = {br(lin_summary['sobressinal_pct'])}%\n(em relação ao valor final {br(final_cpu, 1)}%)",
                xy=(7, 42.5), color=INK, fontsize=9.5)
    ac.annotate("+8 pp em t = 45 s", xy=(45.4, 56), xytext=(50, 60), color=INK, fontsize=9,
                arrowprops={"arrowstyle": "->", "color": INK_2})
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_ylim(38, 70)
    ac.set_title("Resposta do P: a CPU não chega a 65% (sem integrador)", color=INK, loc="left")
    ac.legend(loc="lower right", frameon=False, fontsize=9)
    al.plot(t, lin.requested_limit_requests, color=BLUE, lw=2, label="Limite solicitado (linear)")
    al.step(t, con.requested_limit_requests, where="post", color=ORANGE, lw=1.6, ls="--",
            label="Limite solicitado aplicado (inteiro)")
    al.plot(t, lin.admitted_limit_requests, color=AQUA, lw=2, label="Limite efetivo L_ef = 300 + x")
    for level in (p.min_limit_requests, p.max_limit_requests):
        al.axhline(level, color=INK_2, ls=":", lw=1.2)
    al.text(0.5, p.max_limit_requests - 55, "máx. 1.200", color=INK_2, fontsize=9)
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
    ac.plot(t[sel], open_loop.measured_cpu_percent[sel], color=YELLOW, lw=2, label="Malha aberta (u = 625 fixo)")
    ac.plot(t[sel], lin.measured_cpu_percent[sel], color=BLUE, lw=2, label="P linear")
    ac.plot(t[sel], con.measured_cpu_percent[sel], color=ORANGE, lw=2, ls="--", label="P com restrições")
    ac.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65%")
    factor = 1.0 / (1.0 + p.gain_pp_per_request * ADOPTED_GAINS.kp)
    ac.annotate(f"S(0) = 1/(1 + k·Kp) = {br(factor, 3)}\n⇒ perturbação eleva a CPU em {br(8 * factor, 2)} pp",
                xy=(57, 46.5), color=INK, fontsize=9.5)
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_ylim(40, 76)
    ac.set_title("Perturbação de +8 pp na saída (t ≥ 45 s): o P só atenua, não elimina", color=INK, loc="left")
    ac.legend(loc="center right", frameon=False, fontsize=9)
    al.plot(t[sel], p.nominal_limit_requests + u_open[sel], color=YELLOW, lw=2, label="Malha aberta")
    al.plot(t[sel], lin.requested_limit_requests[sel], color=BLUE, lw=2, label="P linear")
    al.step(t[sel], con.requested_limit_requests[sel], where="post", color=ORANGE, lw=1.6, ls="--",
            label="P com restrições")
    al.axhline(p.min_limit_requests, color=INK_2, ls=":", lw=1.2)
    al.text(80, p.min_limit_requests + 12, "mín. 300", color=INK_2, fontsize=9)
    al.set_ylabel("Limite solicitado (req.)")
    al.set_xlabel("Tempo (s)")
    al.legend(loc="center right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_kp_influence(p: ModelParameters, t: np.ndarray, path: Path) -> None:
    """ωₙ(Kp) e ζ(Kp), com as fronteiras clássicas do projeto P (itens 9 e 15)."""
    kps = np.linspace(0.01, 120.0, 1000)
    wn = np.array([natural_frequency(kp, p) for kp in kps])
    zeta = np.array([damping_ratio(kp, p) for kp in kps])
    kp_crit = kp_critical_damping(p)
    kp_mp = kp_for_overshoot(10.0, p)
    fig, (aw, az) = plt.subplots(1, 2, figsize=(11.5, 4.6), layout="constrained")
    for ax in (aw, az):
        _style(ax)
        ax.set_xlabel("Kp (req/pp)")
        ax.axvline(kp_crit, color=MUTED, ls="--", lw=1)
        ax.axvline(kp_mp, color=MUTED, ls="--", lw=1)
    aw.plot(kps, wn, color=BLUE, lw=2)
    aw.set_ylabel("ωₙ (rad/s)")
    aw.set_title("Frequência natural ωₙ(Kp) = √[(1 + 0,04·Kp)/6]", color=INK, loc="left")
    aw.text(kp_crit + 1.5, wn.max() * 0.93, f"Kp = {br(kp_crit, 3)}\n(ζ = 1)", color=INK_2, fontsize=9)
    aw.text(kp_mp + 1.5, wn.max() * 0.6, f"Kp = {br(kp_mp, 1)}\n(Mp = 10%)", color=INK_2, fontsize=9)
    az.plot(kps, zeta, color=ORANGE, lw=2)
    az.axhline(0.591, color=INK_2, ls=":", lw=1.4)
    az.axhline(1.0, color=INK_2, ls=":", lw=1.4)
    az.set_ylabel("ζ (−)")
    az.set_title("Amortecimento ζ(Kp) = 5/(12·ωₙ(Kp))", color=INK, loc="left")
    az.text(80, 0.61, "ζ = 0,591 (Mp = 10%)", color=INK_2, fontsize=9)
    az.text(80, 1.03, "ζ = 1 (não oscilatório)", color=INK_2, fontsize=9)
    az.set_ylim(0, max(2.0, zeta.max() * 1.05))
    _save(fig, path)


# --------------------------------------------------------------------------- relatório

def _candidate_row(label: str, g: PGains, p: ModelParameters, t: np.ndarray) -> list[str]:
    ev = evaluate_linear(g, p, t)
    s, m = ev["summary"], ev["margins"]
    poles = np.where(np.abs(ev["poles"].imag) < 1e-6, ev["poles"].real, ev["poles"])
    ok = meets(s, m.phase_margin_deg if m else None)
    failed = ", ".join(k[0] for k, v in ok.items() if not v)
    return [label, br(g.kp, 2 if g.kp < 10 or not g.kp.is_integer() else 0),
            br_poles(poles), br(natural_frequency(g.kp, p), 3), br(damping_ratio(g.kp, p), 3),
            br(s["erro_regime_pp"]), br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]),
            br(s["sobressinal_pct"]),
            f"{br(s['limite_solicitado_max_req'], 0)} / {br(s['limite_solicitado_min_req'], 0)}",
            "sim" if all(ok.values()) else f"**não** ({failed})"]


def build_report(p: ModelParameters, t: np.ndarray, out_doc: Path, out_json: Path) -> dict:
    g = ADOPTED_GAINS
    kp_mp = kp_for_overshoot(10.0, p)
    kp_err = kp_for_steady_state_error(1.0, p)
    kp_u = max_kp_without_initial_saturation(p)
    kp_crit = kp_critical_damping(p)

    # Candidatos canônicos + alguns intermediários úteis na redação do item 24.
    candidates = [
        ("Kp = 0,5 (sobreamortecido, lento)", PGains(0.5)),
        (f"Kp = {br(kp_crit, 3)} (ζ = 1, não oscilatório)", PGains(kp_crit)),
        ("Kp = 5", PGains(5.0)),
        ("**Adotado** Kp = 20", g),
        (f"Kp = {br(kp_mp, 2)} (limite Mp = 10%)", PGains(kp_mp)),
        (f"Kp = {br(kp_u, 0)} (limite do salto inicial)", PGains(kp_u)),
        (f"Kp = {br(kp_err, 0)} (limite para e∞ ≤ 1 pp)", PGains(kp_err)),
    ]
    cand_rows = [_candidate_row(label, cg, p, t) for label, cg in candidates]

    adopted = evaluate_linear(g, p, t)
    lin, s_lin, margins = adopted["result"], adopted["summary"], adopted["margins"]
    con = simulate_constrained(t, DiscreteP(g), p)
    s_con = constrained_summary(con, p)
    con_real = simulate_constrained(t, DiscreteP(g), p, saturate=True, integer_limit=False)
    s_con_real = constrained_summary(con_real, p)

    # Robustez: ±20% em cada parâmetro da planta, ganhos fixos.
    robust_rows = []
    for name, field, factor in [("Nominal", None, 1.0), ("k −20%", "gain_pp_per_request", 0.8),
                                ("k +20%", "gain_pp_per_request", 1.2), ("τ₁ −20%", "admission_time_s", 0.8),
                                ("τ₁ +20%", "admission_time_s", 1.2), ("τ₂ −20%", "cpu_time_s", 0.8),
                                ("τ₂ +20%", "cpu_time_s", 1.2)]:
        pv = p if field is None else replace(p, **{field: getattr(p, field) * factor})
        s = evaluate_linear(g, pv, t)["summary"]
        robust_rows.append([name, br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]),
                            br(s["sobressinal_pct"]), br(s["erro_regime_pp"]),
                            br(s["limite_solicitado_max_req"], 0),
                            br(s["limite_solicitado_min_req"], 0)])

    # Período de atualização (sem saturação nem arredondamento).
    disc_rows = []
    for ts in (0.1, 0.5, 1.0, 2.0):
        res = simulate_constrained(t, DiscreteP(g), p, saturate=False, integer_limit=False,
                                   update_period_s=ts)
        s = constrained_summary(res, p)
        disc_rows.append([br(ts, 1), br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]),
                          br(s["sobressinal_pct"]), br(s["erro_regime_pp"], 3),
                          br(s["limite_solicitado_max_req"], 0),
                          br(s["limite_solicitado_min_req"], 0),
                          br(float(np.max(np.abs(res.measured_cpu_percent - lin.measured_cpu_percent))), 3)])

    rounding_effect = float(np.max(np.abs(con.measured_cpu_increment_pp - con_real.measured_cpu_increment_pp)))
    before = int(np.searchsorted(t, p.disturbance_start_s)) - 1
    cpu_before = p.nominal_cpu_percent + lin.measured_cpu_increment_pp[before]
    cpu_after = lin.measured_cpu_percent[-1]
    rise = float(lin.measured_cpu_increment_pp[-1] - lin.measured_cpu_increment_pp[before])

    rf = routh_first_column(g, p)
    char = characteristic_polynomial(g, p)
    head_main = ["Cenário", "tr (s)", "ts (s)", "Mp (%)", "Erro antes de 45 s (pp)",
                 "Erro em 90 s (pp)", "L_s máx/mín (req.)", "Saturou?"]

    def main_row(label: str, s: dict, desired: bool) -> list[str]:
        key = "solicitado" if desired else "aplicado"
        return [label, br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]), br(s["sobressinal_pct"]),
                br(s["erro_antes_perturbacao_pp"], 3), br(s["erro_final_pp"], 3),
                f"{br(s[f'limite_{key}_max_req'], 0)} / {br(s[f'limite_{key}_min_req'], 0)}",
                "sim" if s["saturou"] else "não"]

    ok_lin = meets(s_lin, margins.phase_margin_deg)
    ok_con = meets(s_con, margins.phase_margin_deg, linear=False)
    req_rows = [[name, desc, mark(ok_lin[k]), mark(ok_con[k])] for k, name, desc in [
        ("a_subida", "a. Subida 10–90%", f"≤ 8 s → {br(s_lin['tempo_subida_s'])} / {br(s_con['tempo_subida_s'])} s"),
        ("b_acomodacao", "b. Acomodação 2%", f"≤ 18 s → {br(s_lin['tempo_acomodacao_s'])} / {br(s_con['tempo_acomodacao_s'])} s"),
        ("c_sobressinal", "c. Sobressinal", f"≤ 10% → {br(s_lin['sobressinal_pct'])} / {br(s_con['sobressinal_pct'])}%"),
        ("d_erro", "d. Erro em regime", f"≤ 1 pp → {br(abs(s_lin['erro_regime_pp']), 2)} / {br(abs(s_con['erro_regime_pp']), 2)} pp"),
        ("e_margem_fase", "e. Margem de fase", f"≥ 45° → {br(margins.phase_margin_deg, 1)}°"),
        ("f_limite", "f. Limite 300–1.200",
         f"{br(s_lin['limite_solicitado_min_req'], 0)}–{br(s_lin['limite_solicitado_max_req'], 0)} / "
         f"{br(s_con['limite_aplicado_min_req'], 0)}–{br(s_con['limite_aplicado_max_req'], 0)} req."),
    ]]

    doc = f"""# P — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.p_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [p.md](p.md).

## Ganhos adotados

- `Kp = {br(g.kp)} req/pp`; `C(s) = 20`.
- Equação característica: `{br(char[0], 1)}s² + {br(char[1], 1)}s + {br(char[2], 2)} = 0`.
- Polos de malha fechada: `{br_poles(adopted["poles"], 4)}` s⁻¹.
- Frequência natural ωₙ = {br(natural_frequency(g.kp, p), 4)} rad/s; amortecimento ζ = {br(damping_ratio(g.kp, p), 4)}.
- Primeira coluna de Routh: `{", ".join(br(v, 4) for v in rf)}` (todos positivos ⇒ estável).
- Margens: MG = ∞ e MF = ∞ — `|L(jω)| ≤ k·Kp = {br(p.gain_pp_per_request * g.kp, 2)} < 1` em toda frequência, não há cruzamento de 0 dB nem de −180°.
- Ganho estático T(0) = k·Kp/(1 + k·Kp) = {br(dc_gain(g, p), 4)}.

## Limites teóricos do P

- Discriminante zero: Kp = {br(kp_crit, 4)} req/pp ⇒ **ζ = 1** (resposta não oscilatória).
- Sobressinal de 10%: ζ = 0,591 ⇒ Kp = {br(kp_mp, 2)} req/pp.
- Erro em regime ≤ 1 pp: Kp ≥ {br(kp_err, 0)} req/pp.
- Salto inicial do comando `u(0⁺) = 25·Kp ≤ 900`: Kp ≤ {br(kp_u, 0)} req/pp.
- **Incompatibilidade**: as faixas Kp ≤ {br(kp_mp, 2)} (requisito c) e Kp ≥ {br(kp_err, 0)} (requisito d) **não se intersectam**. Nenhum P atende c e d simultaneamente (Lema de incompatibilidade, item 24).
- Valor adotado: erro de regime `{br(steady_state_error_pp(g.kp, p), 2)} pp`; CPU em regime `{br(cpu_before, 2)}%` antes da perturbação e `{br(cpu_after, 2)}%` depois (aumento de `{br(rise, 2)} pp`).

## Candidatos de sintonia (modelo linear)

Erro de regime = 25 pp − valor final. L_s máx/mín são os limites solicitados no modelo linear.

{md_table(["Projeto", "Kp (req/pp)", "Polos de MF (s⁻¹)", "ωₙ (rad/s)", "ζ", "Erro regime (pp)",
           "tr (s)", "ts (s)", "Mp (%)", "L_s máx / mín", "Atende a–f?"], cand_rows)}

## Desempenho do P adotado

Linear: `C(s)` contínuo, sem limites. Restrito: P discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200] e arredondamento para inteiro.

{md_table(head_main, [main_row("Linear", s_lin, True),
                      main_row("Restrito (saturação + inteiro)", s_con, False),
                      main_row("Restrito, sem arredondamento", s_con_real, False)])}

Efeito isolado do limite inteiro: desvio máximo de `{br(rounding_effect, 3)} pp` em relação ao mesmo P sem arredondamento.
Diferença máxima entre o modelo restrito e o linear: `{br(float(np.max(np.abs(con.measured_cpu_percent - lin.measured_cpu_percent))), 3)} pp`.

### Atendimento aos requisitos (linear / restrito)

{md_table(["Requisito", "Valor (linear / restrito)", "Linear", "Restrito"], req_rows)}

## Robustez a erros de modelo (ganhos fixos, linear)

{md_table(["Planta", "tr (s)", "ts (s)", "Mp (%)", "Erro regime (pp)", "L_s máx (req.)", "L_s mín (req.)"],
          robust_rows)}

Tempos em s, Mp em %. O erro de regime varia com `k`, pois `e∞ = 25/(1 + k·Kp)`.

## Período de atualização do controlador (sem saturação nem arredondamento)

{md_table(["Ts (s)", "tr (s)", "ts (s)", "Mp (%)", "Erro regime (pp)", "L_s máx (req.)", "L_s mín (req.)",
           "Desvio máx. vs. contínuo (pp)"], disc_rows)}
"""
    out_doc.parent.mkdir(parents=True, exist_ok=True)
    out_doc.write_text(doc, encoding="utf-8")

    salvar_resultado(
        out_json, "P",
        ganhos_texto="Kp = 20 req/pp",
        estavel=adopted["stable"], polos=list(adopted["poles"]), margens=margins,
        linear=s_lin, restrito=s_con,
        restrito_descricao=("P discreto com Ts = 0,1 s; L_s saturado em [300, 1.200] e arredondado "
                            "para inteiro; sem integrador, logo sem windup. MG = ∞."),
        extras={
            "ganhos": {"Kp": {"valor": g.kp, "unidade": "req/pp"}},
            "funcao_transferencia": "C(s) = 20",
            "equacao_caracteristica": (
                f"{br(char[0], 1)}s² + {br(char[1], 1)}s + {br(char[2], 2)} = 0"),
            "limites_teoricos": {
                "kp_critico_zeta_1": kp_crit,
                "kp_max_sobressinal_10pct": kp_mp,
                "kp_min_erro_1pp": kp_err,
                "kp_max_salto_inicial": kp_u,
            },
            "cpu_regime_antes_pct": float(cpu_before),
            "cpu_regime_depois_pct": float(cpu_after),
            "aumento_cpu_por_perturbacao_pp": rise,
            "atende_linear": meets(s_lin, margins.phase_margin_deg),
            "atende_restrito": meets(s_con, margins.phase_margin_deg, linear=False),
        },
    )
    return {"lin": lin, "con": con, "s_lin": s_lin, "margins": margins}


def main() -> None:
    parser = argparse.ArgumentParser(description="Análise do controlador P (itens 6–24)")
    parser.add_argument("--figures", type=Path, default=Path("figures/p"))
    parser.add_argument("--doc", type=Path, default=Path("docs/controladores/p_resultados.md"))
    parser.add_argument("--json", type=Path, default=Path("resultados/p.json"))
    args = parser.parse_args()

    p = ModelParameters()
    t = make_time_grid(p)
    out = build_report(p, t, args.doc, args.json)
    figure_kp_influence(p, t, args.figures / "influencia_kp_p.png")
    figure_design_space(p, t, args.figures / "espaco_projeto_p.png")
    figure_root_locus(p, args.figures / "lgr_p.png")
    figure_bode(p, out["margins"], args.figures / "bode_p.png")
    figure_response(p, out["lin"], out["con"], out["s_lin"], args.figures / "resposta_p.png")
    figure_disturbance(p, out["lin"], out["con"], args.figures / "perturbacao_p.png")
    print(f"Tabelas: {args.doc}\nResultados: {args.json}\nFiguras: {args.figures}/")


if __name__ == "__main__":
    main()
