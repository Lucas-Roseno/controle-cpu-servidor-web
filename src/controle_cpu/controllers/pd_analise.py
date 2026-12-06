"""Análise completa do PD (itens 16–24) e exportação para a tabela do item 25.

Uso, na raiz do repositório:

    .venv/bin/python -m controle_cpu.controllers.pd_analise

Gera figuras em ``figures/pd/``, as tabelas numéricas em
``docs/controladores/pd_resultados.md`` e ``resultados/pd.json``.

Os utilitários de formatação, estilo de figura e rastreio de ramos do LGR vêm de
``pi_analise`` (mesmo padrão visual e mesmas convenções do PI).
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
from ..malha_fechada import (ClosedLoopResult, default_inputs, loop_polynomials,
                             simulate_constrained, simulate_linear)
from ..metricas import performance_summary, stability_margins
from ..model import ModelParameters, make_time_grid, simulate_open_loop, step_signal
from .pd import (
    ADOPTED_GAINS,
    DESIGN_CANCELLED_TAU_S,
    DiscretePD,
    PDGains,
    cancelling_gains,
    characteristic_polynomial,
    closed_loop_poles,
    is_stable,
    kp_required_for_error,
    max_hf_gain_for_limit,
    max_kp_without_saturation,
    reduced_second_order,
    routh_first_column,
    steady_state_error_pp,
)
from .pi_analise import (AQUA, BLUE, INK, INK_2, MUTED, ORANGE, REQUIREMENTS, YELLOW, _save, _style,
                         _track_branches, br, br_poles, md_table, mark, meets)

NOISE_SIGMA_PP = 0.2   # ruído de medição HIPOTÉTICO, só para comparar filtros (o modelo base não tem ruído)
N_SWEEP = (1.0, 2.0, 5.0, 10.0, 20.0, 50.0)
N_COLORS = {1.0: BLUE, 2.0: AQUA, 5.0: YELLOW, 10.0: ORANGE}


# --------------------------------------------------------------------------- avaliação

def dc_gain(g: PDGains, p: ModelParameters) -> float:
    """T(0) = k·Kp/(1 + k·Kp): fração da referência alcançada em regime (malha tipo 0)."""
    loop = p.gain_pp_per_request * g.kp
    return loop / (1.0 + loop)


def evaluate_linear(g: PDGains, p: ModelParameters, t: np.ndarray) -> dict:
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


def disturbance_rise_pp(res: ClosedLoopResult, p: ModelParameters) -> float:
    """Aumento da CPU medida causado pela perturbação: z(90 s) − z(45⁻), em pp."""
    t = res.time_s
    before = int(np.searchsorted(t, p.disturbance_start_s)) - 1
    return float(res.measured_cpu_increment_pp[-1] - res.measured_cpu_increment_pp[before])


def noise_std_requests(g: PDGains, p: ModelParameters, t: np.ndarray, update_s: float = 0.1) -> float:
    """Desvio-padrão do ruído no comando, com ruído branco gaussiano na medição (σ = 0,2 pp)."""
    noise = np.random.default_rng(0).normal(0.0, NOISE_SIGMA_PP, t.size)
    _, d = default_inputs(t, p)
    kw = {"saturate": False, "integer_limit": False, "update_period_s": update_s}
    clean = simulate_constrained(t, DiscretePD(g), p, **kw)
    noisy = simulate_constrained(t, DiscretePD(g), p, disturbance_pp=d + noise, **kw)
    return float(np.std(noisy.desired_increment_requests - clean.desired_increment_requests))


# --------------------------------------------------------------------------- figuras

def figure_design_space(p: ModelParameters, t: np.ndarray, path: Path) -> None:
    kps = np.linspace(1.0, 40.0, 79)
    panels = [("erro_regime_pp", "Erro em regime (pp)", REQUIREMENTS["ess"]),
              ("tempo_subida_s", "Tempo de subida (s)", REQUIREMENTS["tr"]),
              ("tempo_acomodacao_s", "Tempo de acomodação 2% (s)", REQUIREMENTS["ts"]),
              ("sobressinal_pct", "Sobressinal (%)", REQUIREMENTS["os"]),
              ("limite_solicitado_max_req", "Limite máximo solicitado (req.)", REQUIREMENTS["lmax"]),
              ("limite_solicitado_min_req", "Limite mínimo solicitado (req.)", REQUIREMENTS["lmin"])]
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 6.8), layout="constrained")
    for n, color in N_COLORS.items():
        data = {key: [] for key, _, _ in panels}
        for kp in kps:
            s = evaluate_linear(cancelling_gains(kp, n, DESIGN_CANCELLED_TAU_S), p, t)["summary"]
            for key in data:
                data[key].append(s[key])
        for ax, (key, _, _) in zip(axes.flat, panels):
            ax.plot(kps, data[key], color=color, lw=2, label=f"N = {br(n, 0)}")
    for ax, (key, title, limit) in zip(axes.flat, panels):
        _style(ax)
        ax.axhline(limit, color=INK_2, ls=":", lw=1.4)
        ax.axvline(ADOPTED_GAINS.kp, color=MUTED, ls="--", lw=1)
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        ax.set_xlabel("Kp (req/pp)")
    axes[0, 0].set_ylim(0, 25)
    axes[0, 0].annotate("requisito: 1 pp", (22, 1), xytext=(15, 6), color=INK_2, fontsize=9,
                        arrowprops={"arrowstyle": "->", "color": INK_2})
    axes[1, 1].set_ylim(250, 2500)
    axes[1, 2].set_ylim(-1500, 700)
    axes[0, 1].set_ylim(0, 9)
    axes[1, 0].set_ylim(0, 12)
    axes[0, 0].text(ADOPTED_GAINS.kp + 0.5, 20, "adotado\nKp = 12", color=INK_2, fontsize=9)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=4, frameon=False)
    fig.suptitle("Espaço de projeto do PD (zero cancela −1/τ₂): linhas pontilhadas = requisitos", color=INK, fontsize=12)
    _save(fig, path)


def figure_root_locus(p: ModelParameters, path: Path) -> None:
    """LGR em função de Kp, com Td e N do projeto fixos (zero em −1/3, polo do filtro em −2/3)."""
    g0 = ADOPTED_GAINS
    kps = np.concatenate([[1e-4], np.logspace(-3, 2.3, 1500)])
    branches = _track_branches(kps, lambda kp: closed_loop_poles(PDGains(kp, g0.td, g0.n), p))
    fig, ax = plt.subplots(figsize=(8.6, 6.2), layout="constrained")
    _style(ax)
    zeta_min = -math.log(0.10) / math.sqrt(math.pi**2 + math.log(0.10) ** 2)
    sigma_min = 4 / REQUIREMENTS["ts"]
    height, slope = 1.0, math.tan(math.acos(zeta_min))
    xs = np.array([-sigma_min, -1.2])
    ax.fill_between(xs, -np.minimum(slope * -xs, height), np.minimum(slope * -xs, height),
                    color="#d6e6f8", zorder=0, label="Região desejada (ζ ≥ 0,59 e σ ≥ 4/18)")
    for sign in (1, -1):
        ax.plot([0, -height / slope], [0, sign * height], color=MUTED, lw=1, ls="--")
    ax.axvline(-sigma_min, color=MUTED, lw=1, ls="--")
    for i in range(branches.shape[1]):
        ax.plot(branches[:, i].real, branches[:, i].imag, color=BLUE, lw=2,
                label="LGR (Kp de 0 a ∞; Td = 1,5 s; N = 1)" if i == 0 else None)
    open_poles = np.array([g0.filter_pole, -1 / p.admission_time_s, -1 / p.cpu_time_s])
    ax.plot(open_poles, np.zeros(3), "x", color=INK, ms=10, mew=2, zorder=5, label="Polos de malha aberta")
    ax.plot([g0.zero], [0], "o", mfc="none", mec=INK, ms=13, mew=2, zorder=6,
            label="Zero do PD (−1/3), cancela o polo −1/3")
    adopted = closed_loop_poles(g0, p)
    ax.plot(adopted.real, adopted.imag, "s", color=ORANGE, ms=9, mec="white", mew=1.5, zorder=3,
            label="Polos adotados (Kp = 12)")
    for pole in adopted:
        if pole.imag >= -1e-9:
            txt = f"{br(pole.real, 3)}" + (f" ± j{br(pole.imag, 3)}" if pole.imag > 1e-9 else "")
            ax.annotate(txt, (pole.real, pole.imag), xytext=(10, 12 if pole.imag > 0 else -20),
                        textcoords="offset points", color=INK, fontsize=9)
    centroid = (open_poles.sum() - g0.zero) / 2
    ax.axvline(centroid, color=YELLOW, lw=1.2, ls="-.", label=f"Assíntota Re = {br(centroid, 3)}")
    ax.set_xlim(-1.2, 0.1)
    ax.set_ylim(-height, height)
    ax.set_xlabel("Re(s) (s⁻¹)")
    ax.set_ylabel("Im(s) (rad/s)")
    ax.set_title("LGR do sistema compensado com PD (Td = 1,5 s, N = 1)", color=INK, loc="left")
    ax.legend(loc="lower left", fontsize=8.5, frameon=False)
    _save(fig, path)


def figure_bode(p: ModelParameters, margins, path: Path) -> None:
    g = ADOPTED_GAINS
    poly = loop_polynomials(g.numerator, g.denominator, p)
    w = np.logspace(-3, 1.5, 800)
    resp = np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w)
    mag = 20 * np.log10(np.abs(resp))
    phase = np.degrees(np.unwrap(np.angle(resp)))
    dc_db = 20 * math.log10(p.gain_pp_per_request * g.kp)
    fig, (am, ap) = plt.subplots(2, 1, figsize=(8.6, 6.4), sharex=True, layout="constrained")
    for ax in (am, ap):
        _style(ax)
    am.semilogx(w, mag, color=BLUE, lw=2)
    am.axhline(0, color=INK_2, ls=":", lw=1.2)
    am.set_ylabel("|L(jω)| (dB)")
    am.set_title("Bode de L(s) = C(s)G(s), PD com Kp = 12, Td = 1,5 s e N = 1", color=INK, loc="left")
    am.annotate(f"|L(0)| = k·Kp = {br(p.gain_pp_per_request * g.kp, 2)} ({br(dc_db, 1)} dB)\n"
                "nunca atinge 0 dB ⇒ sem ωc, MF não se define",
                (1.5e-3, dc_db), xytext=(3e-3, -38), color=INK, fontsize=9,
                arrowprops={"arrowstyle": "->", "color": INK_2})
    ap.semilogx(w, phase, color=BLUE, lw=2)
    ap.axhline(-180, color=INK_2, ls=":", lw=1.2)
    ap.text(1.2e-3, -172, f"∠L = −arctan(2ω) − arctan(1,5ω) > −180° para todo ω finito "
                          f"({br(phase.min(), 1)}° em {br(w.max(), 0)} rad/s) ⇒ MG = ∞", color=INK_2, fontsize=9)
    ap.set_ylim(-190, 10)
    ap.set_ylabel("Fase (°)")
    ap.set_xlabel("ω (rad/s)")
    _save(fig, path)


def figure_response(p: ModelParameters, lin: ClosedLoopResult, con: ClosedLoopResult,
                    lin_summary: dict, g: PDGains, path: Path) -> None:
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
                xy=(7, 42), color=INK, fontsize=9.5)
    ac.annotate("+8 pp em t = 45 s", xy=(45.4, 56), xytext=(50, 60), color=INK, fontsize=9,
                arrowprops={"arrowstyle": "->", "color": INK_2})
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_ylim(38, 68)
    ac.set_title("Resposta do PD: a CPU não chega a 65% (sem integrador)", color=INK, loc="left")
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
    ac.plot(t[sel], lin.measured_cpu_percent[sel], color=BLUE, lw=2, label="PD linear")
    ac.plot(t[sel], con.measured_cpu_percent[sel], color=ORANGE, lw=2, ls="--", label="PD com restrições")
    ac.axhline(p.target_cpu_percent, color=INK_2, ls=":", lw=1.4, label="Referência 65%")
    rise = disturbance_rise_pp(lin, p)
    ac.annotate(f"a perturbação eleva a CPU em {br(rise)} pp\n(8 pp em malha aberta; fator 1/(1 + k·Kp) = {br(1 / (1 + 0.04 * ADOPTED_GAINS.kp), 3)})",
                xy=(57, 43), color=INK, fontsize=9.5)
    ac.set_ylabel("Utilização da CPU (%)")
    ac.set_ylim(40, 76)
    ac.set_title("Perturbação de +8 pp na saída (t ≥ 45 s): o PD só atenua, não elimina", color=INK, loc="left")
    ac.legend(loc="center right", frameon=False, fontsize=9)
    al.plot(t[sel], p.nominal_limit_requests + u_open[sel], color=YELLOW, lw=2, label="Malha aberta")
    al.plot(t[sel], lin.requested_limit_requests[sel], color=BLUE, lw=2, label="PD linear")
    al.step(t[sel], con.requested_limit_requests[sel], where="post", color=ORANGE, lw=1.6, ls="--",
            label="PD com restrições")
    al.axhline(p.min_limit_requests, color=INK_2, ls=":", lw=1.2)
    al.text(80, p.min_limit_requests + 12, "mín. 300", color=INK_2, fontsize=9)
    al.set_ylabel("Limite solicitado (req.)")
    al.set_xlabel("Tempo (s)")
    al.set_ylim(250, 950)
    al.legend(loc="center right", frameon=False, fontsize=9)
    _save(fig, path)


def figure_derivative_filter(p: ModelParameters, t: np.ndarray, sweep: list[dict], path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), layout="constrained")
    (a_ref, a_dist), (a_noise, a_sat) = axes
    for item in sweep:
        n = item["n"]
        if n not in N_COLORS:
            continue
        res = item["linear"]
        a_ref.plot(t, res.requested_limit_requests, color=N_COLORS[n], lw=2, label=f"N = {br(n, 0)}")
        a_dist.plot(t, res.requested_limit_requests, color=N_COLORS[n], lw=2, label=f"N = {br(n, 0)}")
    for ax in (a_ref, a_dist):
        _style(ax)
        ax.set_ylabel("Limite solicitado, modelo linear (req.)")
        ax.set_xlabel("Tempo (s)")
    a_ref.axhline(p.max_limit_requests, color=INK_2, ls=":", lw=1.3)
    a_ref.text(3.9, p.max_limit_requests + 60, "máx. 1.200", color=INK_2, fontsize=9)
    a_ref.set_xlim(-0.2, 6)
    a_ref.set_ylim(250, 3800)
    a_ref.set_title("Salto da referência em t = 0: u(0⁺) = 25·Kp(1 + N)", color=INK, fontsize=11, loc="left")
    a_ref.legend(frameon=False, fontsize=9)
    a_dist.axhline(p.min_limit_requests, color=INK_2, ls=":", lw=1.3)
    a_dist.text(49.2, p.min_limit_requests + 40, "mín. 300", color=INK_2, fontsize=9)
    a_dist.set_xlim(44, 52)
    a_dist.set_ylim(-800, 700)
    a_dist.set_title("Salto da perturbação em t = 45 s: queda de 8·Kp(1 + N)", color=INK, fontsize=11, loc="left")
    ns = [item["n"] for item in sweep]
    a_noise.semilogx(ns, [item["noise_std"] for item in sweep], "o-", color=BLUE, lw=2)
    a_noise.set_xlabel("N = Td/Tf")
    a_noise.set_ylabel(f"σ do comando com ruído de {br(NOISE_SIGMA_PP, 1)} pp (req.)")
    a_noise.set_title("Amplificação de ruído de medição (hipotético)", color=INK, fontsize=11, loc="left")
    a_sat.semilogx(ns, [100 * item["frac_saturated"] for item in sweep], "o-", color=ORANGE, lw=2)
    a_sat.set_xlabel("N = Td/Tf")
    a_sat.set_ylabel("Tempo saturado no modelo restrito (%)")
    a_sat.set_title("Saturação do comando em 300–1.200 (Kp = 12)", color=INK, fontsize=11, loc="left")
    for ax in (a_noise, a_sat):
        _style(ax)
    fig.suptitle("Efeito do filtro derivativo (zero cancela −1/τ₂, Kp = 12 req/pp)", color=INK, fontsize=12)
    _save(fig, path)


# --------------------------------------------------------------------------- relatório

def _candidate_row(label: str, g: PDGains, p: ModelParameters, t: np.ndarray) -> list[str]:
    ev = evaluate_linear(g, p, t)
    s, m = ev["summary"], ev["margins"]
    ok = meets(s, m.phase_margin_deg if m else None)
    failed = ", ".join(k[0] for k, v in ok.items() if not v)
    return [label, br(g.kp), br(g.td, 3), br(g.n, 0), br(g.tf, 3), br_poles(ev["poles"]),
            br(s["erro_regime_pp"]), br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]),
            br(s["sobressinal_pct"]), f"{br(s['limite_solicitado_max_req'], 0)} / {br(s['limite_solicitado_min_req'], 0)}",
            "sim" if all(ok.values()) else f"**não** ({failed})"]


def build_report(p: ModelParameters, t: np.ndarray, out_doc: Path, out_json: Path) -> dict:
    g = ADOPTED_GAINS
    tau1, tau2 = p.admission_time_s, p.cpu_time_s
    candidates = [
        ("**Adotado**: cancela −1/τ₂, N = 1", g),
        ("Cancela −1/τ₂, N = 1, Kp no limite (14,06)", cancelling_gains(14.06, 1, tau2)),
        ("Cancela −1/τ₂, N = 2", cancelling_gains(11.0, 2, tau2)),
        ("Cancela −1/τ₂, N = 10 (valor usual)", cancelling_gains(3.0, 10, tau2)),
        ("Cancela −1/τ₁, N = 1", cancelling_gains(12.0, 1, tau1)),
        ("Sem cancelamento (Td = 3 s, N = 10)", PDGains(3.0, 3.0, 10.0)),
        ("Kp alto, N = 1 (erro menor)", cancelling_gains(30.0, 1, tau2)),
    ]
    cand_rows = [_candidate_row(label, cg, p, t) for label, cg in candidates]

    adopted = evaluate_linear(g, p, t)
    lin, s_lin, margins = adopted["result"], adopted["summary"], adopted["margins"]
    con = simulate_constrained(t, DiscretePD(g), p)
    s_con = constrained_summary(con, p)
    con_real = simulate_constrained(t, DiscretePD(g), p, saturate=True, integer_limit=False)
    s_con_real = constrained_summary(con_real, p)
    wn, zeta = reduced_second_order(g, tau1, p)

    # Robustez: ±20% em cada parâmetro da planta, ganhos fixos.
    robust_rows = []
    for name, field, factor in [("Nominal", None, 1.0), ("k −20%", "gain_pp_per_request", 0.8),
                                ("k +20%", "gain_pp_per_request", 1.2), ("τ₁ −20%", "admission_time_s", 0.8),
                                ("τ₁ +20%", "admission_time_s", 1.2), ("τ₂ −20%", "cpu_time_s", 0.8),
                                ("τ₂ +20%", "cpu_time_s", 1.2)]:
        pv = p if field is None else replace(p, **{field: getattr(p, field) * factor})
        s = evaluate_linear(g, pv, t)["summary"]
        robust_rows.append([name, br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]), br(s["sobressinal_pct"]),
                            br(s["erro_regime_pp"]), br(s["limite_solicitado_max_req"], 0),
                            br(s["limite_solicitado_min_req"], 0)])

    # Período de atualização (sem saturação nem arredondamento).
    disc_rows = []
    for ts in (0.1, 0.5, 1.0, 2.0):
        res = simulate_constrained(t, DiscretePD(g), p, saturate=False, integer_limit=False, update_period_s=ts)
        s = constrained_summary(res, p)
        disc_rows.append([br(ts, 1), br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]), br(s["sobressinal_pct"]),
                          br(s["erro_regime_pp"], 3), br(s["limite_solicitado_max_req"], 0),
                          br(s["limite_solicitado_min_req"], 0),
                          br(float(np.max(np.abs(res.measured_cpu_percent - lin.measured_cpu_percent))), 3)])

    # Varredura de N: Kp fixo, zero cancelando −1/τ₂.
    sweep, sweep_rows = [], []
    for n in N_SWEEP:
        gn = cancelling_gains(g.kp, n, tau2)
        ev = evaluate_linear(gn, p, t)
        rc = simulate_constrained(t, DiscretePD(gn), p)
        sc = constrained_summary(rc, p)
        item = {"n": n, "linear": ev["result"], "noise_std": noise_std_requests(gn, p, t),
                "frac_saturated": sc["fracao_tempo_saturado"]}
        sweep.append(item)
        s = ev["summary"]
        sweep_rows.append([br(n, 0), br(gn.td, 3), br(gn.tf, 3), br(gn.hf_gain, 0),
                           br(s["limite_solicitado_max_req"], 0), br(s["limite_solicitado_min_req"], 0),
                           br(s["tempo_subida_s"]), br(s["tempo_acomodacao_s"]), br(item["noise_std"], 2),
                           br(100 * sc["fracao_tempo_saturado"], 1),
                           br(float(np.max(np.abs(rc.measured_cpu_percent - ev["result"].measured_cpu_percent))), 2)])

    rounding_effect = float(np.max(np.abs(con.measured_cpu_increment_pp - con_real.measured_cpu_increment_pp)))
    before = int(np.searchsorted(t, p.disturbance_start_s)) - 1
    cpu_before, cpu_after = p.nominal_cpu_percent + lin.measured_cpu_increment_pp[before], lin.measured_cpu_percent[-1]
    rise = disturbance_rise_pp(lin, p)

    rf = routh_first_column(g, p)
    char = characteristic_polynomial(g, p)
    head_main = ["Cenário", "tr (s)", "ts (s)", "Mp (%)", "Erro antes de 45 s (pp)", "Erro em 90 s (pp)",
                 "L_s máx/mín (req.)", "Saturou?"]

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
        ("e_margem_fase", "e. Margem de fase", "≥ 45° → sem cruzamento de 0 dB (|L| < 1): MF não definida (∞)"),
        ("f_limite", "f. Limite 300–1.200", f"{br(s_lin['limite_solicitado_min_req'], 0)}–{br(s_lin['limite_solicitado_max_req'], 0)} / "
                                             f"{br(s_con['limite_aplicado_min_req'], 0)}–{br(s_con['limite_aplicado_max_req'], 0)} req."),
    ]]

    kp_n = {n: max_kp_without_saturation(n, p) for n in (0.5, 1.0, 1.5, 2.0)}
    doc = f"""# PD — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pd_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pd.md](pd.md).

## Ganhos adotados

- `Kp = {br(g.kp)} req/pp`, `Td = {br(g.td, 2)} s`, `N = {br(g.n, 0)}` ⇒ `Tf = Td/N = {br(g.tf, 2)} s`, `Kd = Kp·Td = {br(g.kd, 1)} req·s/pp`.
- `C(s) = Kp[(Td + Tf)s + 1]/(Tf·s + 1) = 12(3s + 1)/(1,5s + 1)`; ganho em alta frequência `C(∞) = Kp(1 + N) = {br(g.hf_gain, 0)} req/pp`.
- Zero do PD em `{br(g.zero, 3)} s⁻¹` (cancela o polo da planta em −1/τ₂); polo do filtro em `{br(g.filter_pole, 3)} s⁻¹`.
- Equação característica: `{br(char[0], 1)}s³ + {br(char[1], 1)}s² + {br(char[2], 2)}s + {br(char[3], 2)} = 0`.
- Polos de malha fechada: `{br_poles(adopted["poles"], 4)}` s⁻¹ (o par complexo e o polo −1/3, que a malha de r para z não excita).
- Malha reduzida de 2ª ordem (r → z): `ωₙ = {br(wn, 4)} rad/s`, `ζ = {br(zeta, 4)}`.
- Primeira coluna de Routh: `{", ".join(br(v, 4) for v in rf)}` (todos positivos ⇒ estável).
- Margens: MG = ∞ e MF = ∞ (sem cruzamento: `|L(0)| = k·Kp = {br(p.gain_pp_per_request * g.kp, 2)} < 1`).

## Limites teóricos do PD (sem integrador)

- Erro de regime para degrau de referência: `e∞ = 25/(1 + 0,04Kp)`. Para `e∞ ≤ 1 pp` seria preciso `Kp ≥ {br(kp_required_for_error(1.0, p), 0)} req/pp`.
- Salto da referência: `u(0⁺) = 25·Kp(1 + N) ≤ 900` ⇒ `Kp(1 + N) ≤ {br(max_hf_gain_for_limit(p), 0)} req/pp`.
- Maior `Kp` com comando linear em [300, 1.200] no cenário completo (incluindo o salto de 8 pp em t = 45 s): {"; ".join(f"N = {br(n, 1)} → {br(v, 2)}" for n, v in kp_n.items())} req/pp.
- Valor adotado: erro de regime `{br(steady_state_error_pp(g.kp, p), 2)} pp`; CPU em regime `{br(cpu_before, 2)}%` antes da perturbação e `{br(cpu_after, 2)}%` depois (aumento de `{br(rise, 2)} pp`).

## Candidatos de sintonia (modelo linear)

Erro de regime = 25 pp − valor final. L_s máx/mín são os limites solicitados no modelo linear.

{md_table(["Projeto", "Kp (req/pp)", "Td (s)", "N", "Tf (s)", "Polos de MF (s⁻¹)", "Erro regime (pp)", "tr (s)",
           "ts (s)", "Mp (%)", "L_s máx / mín", "Atende a–f?"], cand_rows)}

## Desempenho do PD adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PD discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200] e arredondamento para inteiro.

{md_table(head_main, [main_row("Linear", s_lin, True),
                      main_row("Restrito (saturação + inteiro)", s_con, False),
                      main_row("Restrito, sem arredondamento", s_con_real, False)])}

Efeito isolado do limite inteiro: desvio máximo de `{br(rounding_effect, 3)} pp` em relação ao mesmo PD sem arredondamento.
Diferença máxima entre o modelo restrito e o linear: `{br(float(np.max(np.abs(con.measured_cpu_percent - lin.measured_cpu_percent))), 3)} pp`.

### Atendimento aos requisitos (linear / restrito)

{md_table(["Requisito", "Valor (linear / restrito)", "Linear", "Restrito"], req_rows)}

## Robustez a erros de modelo (ganhos fixos, linear)

{md_table(["Planta", "tr (s)", "ts (s)", "Mp (%)", "Erro regime (pp)", "L_s máx (req.)", "L_s mín (req.)"], robust_rows)}

Tempos em s, Mp em %. O erro de regime varia com `k`, pois `e∞ = 25/(1 + k·Kp)`.

## Período de atualização do controlador (sem saturação nem arredondamento)

{md_table(["Ts (s)", "tr (s)", "ts (s)", "Mp (%)", "Erro regime (pp)", "L_s máx (req.)", "L_s mín (req.)",
           "Desvio máx. vs. contínuo (pp)"], disc_rows)}

## Filtro derivativo: varredura de N (Kp = 12; zero cancela −1/τ₂ ⇒ Td + Tf = 3 s)

Ruído de medição branco e gaussiano de σ = {br(NOISE_SIGMA_PP, 1)} pp, **hipotético** (o modelo base não tem ruído), com Ts = 0,1 s.
O modelo restrito usa saturação em [300, 1.200] e limite inteiro.

{md_table(["N", "Td (s)", "Tf (s)", "C(∞) (req/pp)", "L_s máx lin.", "L_s mín lin.", "tr (s)", "ts (s)",
           "σ do comando (req.)", "Tempo saturado (%)", "Desvio restrito vs. linear (pp)"], sweep_rows)}
"""
    out_doc.parent.mkdir(parents=True, exist_ok=True)
    out_doc.write_text(doc, encoding="utf-8")

    salvar_resultado(
        out_json, "PD",
        ganhos_texto="Kp = 12 req/pp; Td = 1,5 s; N = 1 (Tf = 1,5 s)",
        estavel=adopted["stable"], polos=list(adopted["poles"]), margens=margins,
        linear=s_lin, restrito=s_con,
        restrito_descricao=("PD discreto com Ts = 0,1 s e derivada filtrada (Euler regressivo); L_s saturado em "
                            "[300, 1.200] e arredondado para inteiro; sem integrador, logo sem windup. "
                            "MF indefinida, pois |L(jω)| < 1 em toda frequência (sem cruzamento de 0 dB)"),
        extras={
            "ganhos": {"Kp": {"valor": g.kp, "unidade": "req/pp"},
                       "Td": {"valor": g.td, "unidade": "s"},
                       "N": {"valor": g.n, "unidade": "adimensional"},
                       "Tf": {"valor": g.tf, "unidade": "s"}},
            "funcao_transferencia": "C(s) = 12(3s + 1)/(1,5s + 1)",
            "equacao_caracteristica": (
                f"{br(char[0], 1)}s³ + {br(char[1], 1)}s² + {br(char[2], 2)}s + {br(char[3], 2)} = 0"),
            "limites_teoricos": {"kp_necessario_para_erro_1pp": kp_required_for_error(1.0, p),
                                 "ganho_hf_maximo_req_por_pp": max_hf_gain_for_limit(p),
                                 "kp_maximo_sem_saturar_N1": kp_n[1.0]},
            "cpu_regime_antes_pct": float(cpu_before),
            "cpu_regime_depois_pct": float(cpu_after),
            "aumento_cpu_por_perturbacao_pp": rise,
            "atende_linear": meets(s_lin, margins.phase_margin_deg),
            "atende_restrito": meets(s_con, margins.phase_margin_deg, linear=False),
        },
    )
    return {"lin": lin, "con": con, "s_lin": s_lin, "margins": margins, "sweep": sweep}


def main() -> None:
    parser = argparse.ArgumentParser(description="Análise do controlador PD (itens 16–24)")
    parser.add_argument("--figures", type=Path, default=Path("figures/pd"))
    parser.add_argument("--doc", type=Path, default=Path("docs/controladores/pd_resultados.md"))
    parser.add_argument("--json", type=Path, default=Path("resultados/pd.json"))
    args = parser.parse_args()

    p = ModelParameters()
    t = make_time_grid(p)
    out = build_report(p, t, args.doc, args.json)
    figure_design_space(p, t, args.figures / "espaco_projeto_pd.png")
    figure_root_locus(p, args.figures / "lgr_pd.png")
    figure_bode(p, out["margins"], args.figures / "bode_pd.png")
    figure_response(p, out["lin"], out["con"], out["s_lin"], ADOPTED_GAINS, args.figures / "resposta_pd.png")
    figure_disturbance(p, out["lin"], out["con"], args.figures / "perturbacao_pd.png")
    figure_derivative_filter(p, t, out["sweep"], args.figures / "filtro_derivativo_pd.png")
    print(f"Tabelas: {args.doc}\nResultados: {args.json}\nFiguras: {args.figures}/")


if __name__ == "__main__":
    main()
