"""Demonstração da planta aberta, sem controlador."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .model import ModelParameters, make_time_grid, simulate_open_loop, step_signal


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulação de referência da planta aberta")
    parser.add_argument("--output", type=Path, default=Path("figures/resposta_planta_aberta.png"))
    args = parser.parse_args()

    p = ModelParameters()
    time = make_time_grid(p)
    u = step_signal(time, p.equilibrium_command_requests)
    d = step_signal(time, p.disturbance_pp, p.disturbance_start_s)
    result = simulate_open_loop(time, u, d, p)

    fig, (ax_cpu, ax_limit) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout="constrained")
    ax_cpu.plot(time, result.measured_cpu_percent, label="CPU medida: planta aberta", color="#2456a5")
    ax_cpu.plot(time, p.nominal_cpu_percent + result.plant_cpu_increment_pp,
                label="CPU sem perturbação", color="#51a3a3", linestyle="--")
    ax_cpu.axhline(p.target_cpu_percent, color="#c45436", linestyle=":", label="Referência: 65%")
    ax_cpu.axvline(p.disturbance_start_s, color="#666666", linestyle="--", alpha=0.7)
    ax_cpu.set_ylabel("Utilização da CPU (%)")
    ax_cpu.set_ylim(38, 78)
    ax_cpu.grid(alpha=0.25)
    ax_cpu.legend(loc="lower right")

    ax_limit.step(time, result.requested_limit_requests, where="post", label="Limite solicitado")
    ax_limit.plot(time, p.nominal_limit_requests + result.admitted_increment_requests,
                  label="Limite efetivo (estado de admissão)")
    ax_limit.axhline(p.max_limit_requests, color="#c45436", linestyle=":", label="Máximo: 1.200")
    ax_limit.set_xlabel("Tempo (s)")
    ax_limit.set_ylabel("Requisições concorrentes")
    ax_limit.grid(alpha=0.25)
    ax_limit.legend(loc="lower right")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180)
    plt.close(fig)
    print(f"Figura salva em {args.output}")
    print(f"Comando aberto de equilíbrio sem perturbação: {p.equilibrium_command_requests:.0f} requisições incrementais")
    print("A perturbação sustentada eleva a saída aberta; rejeição requer controlador.")


if __name__ == "__main__":
    main()
