"""Simulação em malha fechada, reutilizável por P, PI, PD e PID.

Dois cenários, mantidos separados conforme o enunciado:

1. ``simulate_linear``: modelo linear irrestrito. O controlador é dado por
   C(s) = num_c/den_c (próprio). As saídas são obtidas das funções de
   transferência de malha fechada, com entradas r e d em retenção de ordem
   zero (exato para degraus que ocorrem em amostras da grade):

       Z = T·R + S·D,   U = C·S·(R − D),   T = CG/(1+CG),   S = 1/(1+CG).

2. ``simulate_constrained``: implementação discreta com período de
   atualização Ts. Em cada atualização, nesta ordem:

       e = r − z  →  v = controlador(e)        (incremento desejado)
       L = 300 + v  →  L_sat = clip(L, 300, 1200)  (saturação)
       L_ap = round(L_sat)                     (inteiro, se solicitado)
       u = L_ap − 300                          (mantido até a próxima atualização)

   O controlador é informado de ``L_sat − 300`` para tratar o windup. A planta
   é integrada exatamente entre amostras, como em ``simulate_open_loop``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import signal
from scipy.linalg import expm

from .model import ModelParameters, step_signal


@dataclass(frozen=True)
class ClosedLoopResult:
    time_s: NDArray[np.float64]
    reference_increment_pp: NDArray[np.float64]
    desired_increment_requests: NDArray[np.float64]
    requested_increment_requests: NDArray[np.float64]
    admitted_increment_requests: NDArray[np.float64]
    plant_cpu_increment_pp: NDArray[np.float64]
    disturbance_pp: NDArray[np.float64]
    measured_cpu_increment_pp: NDArray[np.float64]
    measured_cpu_percent: NDArray[np.float64]
    requested_limit_requests: NDArray[np.float64]
    admitted_limit_requests: NDArray[np.float64]


class DiscreteController(Protocol):
    """Interface mínima de um controlador discreto para ``simulate_constrained``."""

    def reset(self) -> None: ...

    def command(self, error_pp: float, measured_pp: float, dt_s: float) -> float:
        """Incremento desejado do limite, em requisições, antes das restrições."""

    def commit(self, error_pp: float, desired: float, saturated: float, dt_s: float) -> None:
        """Atualiza estados internos após conhecer o comando saturado."""


def default_inputs(time_s: NDArray, p: ModelParameters) -> tuple[NDArray, NDArray]:
    """Referência de 25 pp em t=0 e perturbação de +8 pp em t=45 s."""
    return (step_signal(time_s, p.reference_increment_pp),
            step_signal(time_s, p.disturbance_pp, p.disturbance_start_s))


def loop_polynomials(num_c: ArrayLike, den_c: ArrayLike, p: ModelParameters) -> dict[str, NDArray]:
    """Polinômios de L, T, S e C·S para G(s) = k/[(τ₁s+1)(τ₂s+1)]."""
    nc, dc = np.atleast_1d(np.asarray(num_c, float)), np.atleast_1d(np.asarray(den_c, float))
    nl, dl = np.polymul(nc, p.numerator), np.polymul(dc, p.denominator)
    char = np.polyadd(dl, nl)
    return {"L_num": nl, "L_den": dl, "char": char,
            "T_num": nl, "S_num": dl, "CS_num": np.polymul(nc, p.denominator)}


def _lsim(num: NDArray, den: NDArray, t: NDArray, x: NDArray) -> NDArray:
    if not np.any(x):
        return np.zeros_like(t)
    _, y, _ = signal.lsim((num, den), x, t, interp=False)
    return np.asarray(y, float)


def simulate_linear(
    time_s: ArrayLike,
    num_c: ArrayLike,
    den_c: ArrayLike,
    parameters: ModelParameters | None = None,
    reference_pp: ArrayLike | None = None,
    disturbance_pp: ArrayLike | None = None,
) -> ClosedLoopResult:
    """Malha fechada linear, sem saturação nem arredondamento."""
    p = parameters or ModelParameters()
    t = np.asarray(time_s, float)
    r0, d0 = default_inputs(t, p)
    r = r0 if reference_pp is None else np.asarray(reference_pp, float)
    d = d0 if disturbance_pp is None else np.asarray(disturbance_pp, float)
    poly = loop_polynomials(num_c, den_c, p)
    char = poly["char"]
    z = _lsim(poly["T_num"], char, t, r) + _lsim(poly["S_num"], char, t, d)
    u = _lsim(poly["CS_num"], char, t, r - d)
    # Estado de admissão: X = U/(τ₁s+1).
    x = _lsim(poly["CS_num"], np.polymul(char, [p.admission_time_s, 1.0]), t, r - d)
    return _pack(t, r, u, u, x, z - d, d, p)


def _pack(t, r, v, u, x, y, d, p: ModelParameters) -> ClosedLoopResult:
    z = y + d
    return ClosedLoopResult(
        time_s=t,
        reference_increment_pp=r,
        desired_increment_requests=v,
        requested_increment_requests=u,
        admitted_increment_requests=x,
        plant_cpu_increment_pp=y,
        disturbance_pp=d,
        measured_cpu_increment_pp=z,
        measured_cpu_percent=p.nominal_cpu_percent + z,
        requested_limit_requests=p.nominal_limit_requests + u,
        admitted_limit_requests=p.nominal_limit_requests + x,
    )


def simulate_constrained(
    time_s: ArrayLike,
    controller: DiscreteController,
    parameters: ModelParameters | None = None,
    reference_pp: ArrayLike | None = None,
    disturbance_pp: ArrayLike | None = None,
    saturate: bool = True,
    integer_limit: bool = True,
    update_period_s: float | None = None,
) -> ClosedLoopResult:
    """Controlador discreto com saturação 300–1200 e limite inteiro opcionais.

    ``update_period_s`` deve ser múltiplo do passo da grade (padrão: o passo).
    Entre atualizações, o comando aplicado fica constante.
    """
    p = parameters or ModelParameters()
    t = np.asarray(time_s, float)
    dt = float(t[1] - t[0])
    if not np.allclose(np.diff(t), dt):
        raise ValueError("A simulação discreta exige grade uniforme.")
    period = dt if update_period_s is None else float(update_period_s)
    every = round(period / dt)
    if every < 1 or not math.isclose(every * dt, period, rel_tol=1e-9):
        raise ValueError("O período de atualização deve ser múltiplo do passo da grade.")
    r0, d0 = default_inputs(t, p)
    r = r0 if reference_pp is None else np.asarray(reference_pp, float)
    d = d0 if disturbance_pp is None else np.asarray(disturbance_pp, float)

    a = np.array([[-1 / p.admission_time_s, 0, 1 / p.admission_time_s],
                  [p.gain_pp_per_request / p.cpu_time_s, -1 / p.cpu_time_s, 0],
                  [0, 0, 0]], dtype=float)
    transition = expm(a * dt)
    phi, gamma = transition[:2, :2], transition[:2, 2]

    n = t.size
    state = np.zeros(2)
    states = np.zeros((n, 2))
    desired = np.zeros(n)
    applied = np.zeros(n)
    low = p.min_limit_requests - p.nominal_limit_requests
    high = p.max_limit_requests - p.nominal_limit_requests
    controller.reset()
    v = u = 0.0
    for k in range(n):
        states[k] = state
        if k % every == 0:
            z = state[1] + d[k]
            e = r[k] - z
            v = controller.command(e, z, period)
            sat = min(max(v, low), high) if saturate else v
            limit = p.nominal_limit_requests + sat
            if integer_limit:
                limit = math.floor(limit + 0.5)
            u = limit - p.nominal_limit_requests
            controller.commit(e, v, sat, period)
        desired[k], applied[k] = v, u
        state = phi @ state + gamma * u
    return _pack(t, r, desired, applied, states[:, 0], states[:, 1], d, p)
