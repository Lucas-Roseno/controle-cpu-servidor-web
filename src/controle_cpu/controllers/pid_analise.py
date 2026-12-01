"""Reproduz os resultados e as figuras do PID para os itens 16–24."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ..comparacao import salvar_resultado
from ..malha_fechada import loop_polynomials, simulate_constrained
from ..metricas import performance_summary, stability_margins
from ..model import ModelParameters, make_time_grid
from .pid import ADOPTED_GAINS, DiscretePID, simular_adotado


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def run(figures: Path, result_path: Path, report_path: Path) -> None:
    p = ModelParameters()
    t = make_time_grid(p)
    g = ADOPTED_GAINS
    linear, restricted = simular_adotado(t, p)
    poly = loop_polynomials(g.numerator, g.denominator, p)
    poles = np.roots(poly["char"])
    margins = stability_margins(poly["L_num"], poly["L_den"])
    lm = performance_summary(t, linear.measured_cpu_increment_pp,
                             linear.desired_increment_requests, linear.requested_increment_requests, p,
                             p.reference_increment_pp)
    rm = performance_summary(t, restricted.measured_cpu_increment_pp,
                             restricted.desired_increment_requests, restricted.requested_increment_requests, p)
    salvar_resultado(
        result_path, "PID",
        "Kp = 26 req/pp; Ki = 6,6 req/(pp·s); Kd = 2 req·s/pp; Tf = 0,5 s",
        bool(np.all(poles.real < 0)), list(poles), margins, lm, rm,
        "PID discreto, Ts = 0,1 s; derivada filtrada por Euler regressivo, integração condicional anti-windup; L_s saturado em [300, 1.200] e arredondado para inteiro.",
        {"responsavel_nome": "Arthur Santana", "filtro_derivativo_s": g.tf},
    )

    fig, ax = plt.subplots(figsize=(8, 5))
    lambdas = np.linspace(0, 3, 260)
    den = np.polymul(g.denominator, p.denominator)
    num = np.polymul(g.numerator, p.numerator)
    all_poles = np.array([np.roots(np.polyadd(den, scale * num)) for scale in lambdas])
    for roots in all_poles:
        ax.scatter(roots.real, roots.imag, s=2, color="#4778a8", alpha=.25)
    ax.scatter(poles.real, poles.imag, marker="x", s=75, color="#d7433e", label="PID adotado (λ = 1)")
    ax.axvline(0, color="black", lw=.8)
    ax.set(xlabel="Parte real (s⁻¹)", ylabel="Parte imaginária (s⁻¹)",
           title="LGR do PID filtrado: λ C(s) G(s)")
    ax.grid(alpha=.3); ax.legend(); _save(fig, figures / "lgr_pid.png")

    w = np.logspace(-3, 2, 1000)
    response = np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    ax1.semilogx(w, 20 * np.log10(abs(response)), color="#2775a8")
    ax1.axhline(0, color="#777", ls="--"); ax1.set(ylabel="Magnitude (dB)")
    ax2.semilogx(w, np.unwrap(np.angle(response)) * 180 / np.pi, color="#bc5d2a")
    ax2.axhline(-180, color="#777", ls="--")
    ax2.set(xlabel="Frequência (rad/s)", ylabel="Fase (graus)")
    fig.suptitle("Bode da malha aberta compensada: PID filtrado")
    for ax in (ax1, ax2): ax.grid(alpha=.3, which="both")
    _save(fig, figures / "bode_pid.png")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    for label, run_, color in (("Linear", linear, "#2775a8"), ("Restrito", restricted, "#c45634")):
        ax1.plot(t, run_.measured_cpu_percent, label=label, color=color)
        ax2.plot(t, run_.requested_limit_requests, label=label, color=color)
    ax1.axhline(65, color="black", ls="--", label="Referência 65%")
    ax2.axhline(1200, color="#777", ls=":"); ax2.axhline(300, color="#777", ls=":")
    for ax in (ax1, ax2): ax.axvline(45, color="#999", ls="--"); ax.grid(alpha=.3); ax.legend()
    ax1.set(ylabel="CPU medida (%)", title="PID: resposta à referência e perturbação +8 pp")
    ax2.set(xlabel="Tempo (s)", ylabel="Limite solicitado (requisições)")
    _save(fig, figures / "resposta_pid.png")

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(t, restricted.measured_cpu_percent, color="#c45634", label="PID restrito")
    ax.axhline(65, color="black", ls="--", label="Referência 65%")
    ax.axhspan(64.5, 65.5, color="#4a9b76", alpha=.15, label="Faixa de recuperação")
    ax.axvline(45, color="#999", ls="--")
    ax.set(xlim=(40, 75), xlabel="Tempo (s)", ylabel="CPU medida (%)", title="Rejeição da perturbação")
    ax.grid(alpha=.3); ax.legend(); _save(fig, figures / "perturbacao_pid.png")

    stress_reference = np.where(t < 30, 40.0, 25.0)
    aw = simulate_constrained(t, DiscretePID(g, "conditional"), p, reference_pp=stress_reference)
    no_aw = simulate_constrained(t, DiscretePID(g, "none"), p, reference_pp=stress_reference)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    for run_, label, color in ((aw, "Anti-windup", "#2775a8"), (no_aw, "Sem anti-windup", "#c45634")):
        ax1.plot(t, run_.measured_cpu_percent, label=label, color=color)
        ax2.plot(t, run_.desired_increment_requests + 300, label=label, color=color)
    ax1.plot(t, 40 + stress_reference, color="black", ls="--", label="Referência de estresse")
    ax2.axhline(1200, color="#777", ls="--", label="Limite aplicado máximo")
    for ax in (ax1, ax2): ax.axvline(30, color="#999", ls=":"); ax.grid(alpha=.3); ax.legend()
    ax1.set(ylabel="CPU medida (%)", title="Ensaio adicional: referência de 80% por 30 s, depois 65%")
    ax2.set(xlabel="Tempo (s)", ylabel="Limite desejado (requisições)")
    _save(fig, figures / "windup_pid.png")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    def fmt(v: float, digits: int = 2) -> str:
        return "∞" if math.isinf(v) else f"{v:.{digits}f}".replace(".", ",")
    report_path.write_text(
        "# PID — resultados numéricos gerados\n\n"
        "> Gerado por `python -m controle_cpu.controllers.pid_analise`.\n\n"
        f"Polos filtrados: {', '.join(f'{v.real:.4f}{v.imag:+.4f}j' for v in poles)} s⁻¹. "
        f"Margem de fase: {fmt(margins.phase_margin_deg)}°; margem de ganho: {fmt(margins.gain_margin_db)} dB.\n\n"
        "| Cenário | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | MF (°) | Limite mín./máx. (req.) | Recuperação após 45 s (s) |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(
            f"| {name} | {fmt(m['tempo_subida_s'])} | {fmt(m['tempo_acomodacao_s'])} | "
            f"{fmt(m['sobressinal_pct'])} | {fmt(m['erro_regime_pp'], 3)} | "
            f"{fmt(margins.phase_margin_deg)} | {fmt(m['limite_aplicado_min_req'], 0)}–"
            f"{fmt(m['limite_aplicado_max_req'], 0)} | {fmt(m['recuperacao_perturbacao_s'])} |"
            for name, m in (("Linear", lm), ("Restrito", rm)))
        + "\n\nNo cenário nominal, não houve saturação. O ensaio de windup usa outra referência e não entra na tabela comparativa.\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--figures", type=Path, default=Path("figures/pid"))
    parser.add_argument("--json", type=Path, default=Path("resultados/pid.json"))
    parser.add_argument("--doc", type=Path, default=Path("docs/controladores/pid_resultados.md"))
    args = parser.parse_args()
    run(args.figures, args.json, args.doc)


if __name__ == "__main__":
    main()
