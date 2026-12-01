"""PID com derivada filtrada e integração condicional para o Tema 4.

C(s) = Kp + Ki/s + Kd*s/(Tf*s+1). Ganhos em req/pp,
req/(pp*s) e req*s/pp; Tf em segundos. O filtro torna C próprio.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ..model import ModelParameters


@dataclass(frozen=True)
class PIDGains:
    kp: float
    ki: float
    kd: float
    tf: float

    def __post_init__(self) -> None:
        if not all(math.isfinite(v) and v > 0 for v in (self.kp, self.ki, self.kd, self.tf)):
            raise ValueError("Kp, Ki, Kd e Tf devem ser positivos e finitos.")

    @property
    def numerator(self) -> NDArray[np.float64]:
        return np.array([self.kp * self.tf + self.kd,
                         self.kp + self.ki * self.tf, self.ki], dtype=float)

    @property
    def denominator(self) -> NDArray[np.float64]:
        return np.array([self.tf, 1.0, 0.0], dtype=float)


def ideal_pole_placement(sigma: float, zeta: float, third_pole: float,
                         p: ModelParameters | None = None) -> tuple[float, float, float]:
    """Iguala o cúbico do PID ideal a (s+p3)(s²+2σs+ωn²)."""
    if not all(math.isfinite(v) and v > 0 for v in (sigma, zeta, third_pole)) or zeta > 1:
        raise ValueError("Exige σ,p3>0 e 0<ζ≤1.")
    p = p or ModelParameters()
    a2 = p.admission_time_s * p.cpu_time_s
    a1 = p.admission_time_s + p.cpu_time_s
    k = p.gain_pp_per_request
    wn2 = (sigma / zeta) ** 2
    kd = (a2 * (2 * sigma + third_pole) - a1) / k
    kp = (a2 * (wn2 + 2 * sigma * third_pole) - 1) / k
    ki = a2 * wn2 * third_pole / k
    return kp, ki, kd


def filter_time_for_kick(kp: float, kd: float, high_freq_gain: float) -> float:
    """Tf que faz C(∞) = Kp + Kd/Tf igual ao ganho de alta frequência pedido.

    O salto do comando no degrau de referência é u(0⁺) = r·C(∞); com
    r = 25 pp e u ≤ 900 req, exige-se C(∞) ≤ 36 req/pp.
    """
    if not high_freq_gain > kp > 0 or kd <= 0:
        raise ValueError("Exige C(∞) > Kp > 0 e Kd > 0.")
    return kd / (high_freq_gain - kp)


def actuator_time_bound(fraction: float, p: ModelParameters | None = None) -> float:
    """Menor instante em que QUALQUER controlador com 0 ≤ u ≤ u_máx leva y a fraction·r.

    A resposta impulsiva de G é não negativa (duas etapas de 1ª ordem), logo
    y(t) ≤ k·u_máx·[1 + 2e^(−t/2) − 3e^(−t/3)], com igualdade para u = u_máx.
    """
    from scipy.optimize import brentq

    p = p or ModelParameters()
    t1, t2 = p.admission_time_s, p.cpu_time_s
    y_max = p.gain_pp_per_request * (p.max_limit_requests - p.nominal_limit_requests)
    target = fraction * p.reference_increment_pp
    if not 0 < target < y_max:
        raise ValueError("Fração fora do alcance do atuador.")

    def step(t: float) -> float:
        return y_max * (1 - (t1 * math.exp(-t / t1) - t2 * math.exp(-t / t2)) / (t1 - t2)) - target

    return float(brentq(step, 1e-9, 100 * (t1 + t2)))


# Projeto: polos ideais −0,30 ± j0,2646 (ζ = 0,75) e −0,30; C(∞) = 34 req/pp.
DESIGN_SIGMA = 0.30
DESIGN_ZETA = 0.75
DESIGN_THIRD_POLE = 0.30
DESIGN_HIGH_FREQ_GAIN = 34.0
ADOPTED_GAINS = PIDGains(kp=26.0, ki=7.2, kd=10.0, tf=1.25)


@dataclass
class DiscretePID:
    """Euler regressivo na derivada e Euler progressivo na integral.

O anti-windup condicional congela a integral apenas quando o erro empurra
o comando mais para fora do intervalo. A derivada filtrada segue o erro
mesmo durante a saturação. ``none`` existe para comparação de windup.
"""

    gains: PIDGains
    anti_windup: str = "conditional"
    integral_pp_s: float = 0.0
    derivative_req: float = 0.0
    previous_error_pp: float = 0.0

    def __post_init__(self) -> None:
        if self.anti_windup not in ("conditional", "none"):
            raise ValueError("anti_windup deve ser conditional ou none.")

    def reset(self) -> None:
        self.integral_pp_s = 0.0
        self.derivative_req = 0.0
        self.previous_error_pp = 0.0

    def _next_derivative(self, error_pp: float, dt_s: float) -> float:
        return (self.gains.tf * self.derivative_req
                + self.gains.kd * (error_pp - self.previous_error_pp)) / (self.gains.tf + dt_s)

    def command(self, error_pp: float, measured_pp: float, dt_s: float) -> float:
        return (self.gains.kp * error_pp + self.gains.ki * self.integral_pp_s
                + self._next_derivative(error_pp, dt_s))

    def commit(self, error_pp: float, desired: float, saturated: float, dt_s: float) -> None:
        pushing_out = ((desired > saturated and error_pp > 0)
                       or (desired < saturated and error_pp < 0))
        if self.anti_windup == "none" or not pushing_out:
            self.integral_pp_s += error_pp * dt_s
        self.derivative_req = self._next_derivative(error_pp, dt_s)
        self.previous_error_pp = error_pp


def simular_adotado(t: NDArray[np.float64], p: ModelParameters | None = None):
    """Contrato da comparação: retorna cenários linear e restrito."""
    from ..malha_fechada import simulate_constrained, simulate_linear

    p = p or ModelParameters()
    g = ADOPTED_GAINS
    return (simulate_linear(t, g.numerator, g.denominator, p),
            simulate_constrained(t, DiscretePID(g), p))
