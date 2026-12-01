"""Controlador PI (Integrante 3): projeto por alocação de polos e implementação.

    C(s) = Kp + Ki/s = Kp (Ti·s + 1)/(Ti·s),   Ti = Kp/Ki.

Unidades: e em pp, u em requisições; Kp em req/pp e Ki em req/(pp·s).

Com G(s) = k/(a₂s² + a₁s + 1), a₂ = τ₁τ₂ = 6 s², a₁ = τ₁ + τ₂ = 5 s, a
equação característica é

    a₂s³ + a₁s² + (1 + k·Kp)s + k·Ki = 0  →  6s³ + 5s² + (1 + 0,04Kp)s + 0,04Ki = 0.

Como o coeficiente de s² não depende dos ganhos, a soma dos polos de malha
fechada é sempre −a₁/a₂ = −5/6 s⁻¹. O projeto escolhe onde distribuir essa
soma: um par com parte real −σ e amortecimento ζ, e um polo real em
−p₃ = −(a₁/a₂ − 2σ).

A soma fixa limita a parte real do polo mais lento a 5/18 s⁻¹, mas não a
acomodação de 2%: ela depende também dos resíduos de cada modo. O projeto
adotado usa σ = 0,30 > 5/18 para o par e aceita p₃ = 7/30 mais lento, porque
a cauda negativa do polo real compensa o sobressinal do par.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ..model import ModelParameters

ANTI_WINDUP_MODES = ("nenhum", "condicional", "retrocalculo")


@dataclass(frozen=True)
class PIGains:
    kp: float  # req/pp
    ki: float  # req/(pp·s)

    def __post_init__(self) -> None:
        if not (math.isfinite(self.kp) and math.isfinite(self.ki)):
            raise ValueError("Ganhos devem ser finitos.")

    @property
    def ti(self) -> float:
        """Tempo integral Ti = Kp/Ki, em segundos."""
        return math.inf if self.ki == 0 else self.kp / self.ki

    @property
    def zero(self) -> float:
        """Zero do controlador, em s⁻¹: s = −Ki/Kp."""
        return -self.ki / self.kp

    @property
    def numerator(self) -> NDArray[np.float64]:
        return np.array([self.kp, self.ki], dtype=float)

    @property
    def denominator(self) -> NDArray[np.float64]:
        return np.array([1.0, 0.0])


# Ganhos adotados: arredondamento de pole_placement_gains(0.7, 0.30) = (23,55; 6,429).
ADOPTED_GAINS = PIGains(kp=24.0, ki=6.4)
DESIGN_SIGMA = 0.30
DESIGN_ZETA = 0.7


def _plant_coefficients(p: ModelParameters) -> tuple[float, float, float]:
    return p.admission_time_s * p.cpu_time_s, p.admission_time_s + p.cpu_time_s, p.gain_pp_per_request


def optimal_sigma(p: ModelParameters | None = None) -> float:
    """Maior parte real possível do polo mais lento: a₁/(3a₂) = 5/18 s⁻¹."""
    a2, a1, _ = _plant_coefficients(p or ModelParameters())
    return a1 / (3 * a2)


def pole_placement_gains(zeta: float, sigma: float | None = None,
                         p: ModelParameters | None = None) -> PIGains:
    """Ganhos que impõem (s + p₃)(s² + 2σs + ωₙ²), com ωₙ = σ/ζ e p₃ = a₁/a₂ − 2σ.

    Igualando a s³ + (a₁/a₂)s² + [(1 + k·Kp)/a₂]s + k·Ki/a₂:
        Kp = [a₂(ωₙ² + 2σp₃) − 1]/k,   Ki = a₂ωₙ²p₃/k.
    σ = 5/18 iguala as partes reais; σ = 0,30 é o projeto adotado; σ = 1/4 equivale a
    Ti = τ₂ (cancelamento do polo lento); σ = 1/6, a Ti = τ₁.
    """
    p = p or ModelParameters()
    a2, a1, k = _plant_coefficients(p)
    sigma = optimal_sigma(p) if sigma is None else sigma
    if not 0 < zeta <= 1:
        raise ValueError("Use 0 < ζ ≤ 1.")
    p3 = a1 / a2 - 2 * sigma
    if sigma <= 0 or p3 <= 0:
        raise ValueError("Exige 0 < σ < a₁/(2a₂) para manter os três polos no SPE.")
    wn2 = (sigma / zeta) ** 2
    return PIGains(kp=(a2 * (wn2 + 2 * sigma * p3) - 1) / k, ki=a2 * wn2 * p3 / k)


def characteristic_polynomial(g: PIGains, p: ModelParameters | None = None) -> NDArray[np.float64]:
    p = p or ModelParameters()
    return np.polyadd(np.polymul(g.denominator, p.denominator), np.polymul(g.numerator, p.numerator))


def closed_loop_poles(g: PIGains, p: ModelParameters | None = None) -> NDArray[np.complex128]:
    poles = np.roots(characteristic_polynomial(g, p))
    return poles[np.lexsort((poles.imag, poles.real))]


def routh_first_column(g: PIGains, p: ModelParameters | None = None) -> NDArray[np.float64]:
    """Primeira coluna de Routh de a₂s³ + a₁s² + (1 + kKp)s + kKi."""
    p = p or ModelParameters()
    a2, a1, k = _plant_coefficients(p)
    c1, c0 = 1 + k * g.kp, k * g.ki
    return np.array([a2, a1, (a1 * c1 - a2 * c0) / a1, c0])


def ki_stability_limit(kp: float, p: ModelParameters | None = None) -> float:
    """Routh: 0 < Ki < a₁(1 + k·Kp)/(a₂·k) = (1 + 0,04Kp)/0,048."""
    a2, a1, k = _plant_coefficients(p or ModelParameters())
    return a1 * (1 + k * kp) / (a2 * k)


def is_stable(g: PIGains, p: ModelParameters | None = None) -> bool:
    return bool(np.all(routh_first_column(g, p) > 0))


@dataclass
class DiscretePI:
    """PI discreto (Euler progressivo na integral) com anti-windup opcional.

    - ``nenhum``: integra sempre, mesmo saturado (exibe windup).
    - ``condicional``: congela a integral quando o comando está saturado e o
      erro o empurraria ainda mais para a saturação (clamping).
    - ``retrocalculo``: dξ/dt = e + (u_sat − v)/(Ki·Tt), com Tt = Ti por padrão.

    O arredondamento para limite inteiro não aciona o anti-windup: só a
    saturação o faz, pois o resíduo de ±0,5 requisição é desprezível.
    """

    gains: PIGains
    anti_windup: str = "condicional"
    tracking_time_s: float | None = None
    integral_pp_s: float = 0.0

    def __post_init__(self) -> None:
        if self.anti_windup not in ANTI_WINDUP_MODES:
            raise ValueError(f"anti_windup deve ser um de {ANTI_WINDUP_MODES}.")

    def reset(self) -> None:
        self.integral_pp_s = 0.0

    def command(self, error_pp: float, measured_pp: float, dt_s: float) -> float:
        return self.gains.kp * error_pp + self.gains.ki * self.integral_pp_s

    def commit(self, error_pp: float, desired: float, saturated: float, dt_s: float) -> None:
        if self.anti_windup == "nenhum" or self.gains.ki == 0:
            self.integral_pp_s += error_pp * dt_s
        elif self.anti_windup == "condicional":
            pushing_up = desired > saturated and error_pp > 0
            pushing_down = desired < saturated and error_pp < 0
            if not (pushing_up or pushing_down):
                self.integral_pp_s += error_pp * dt_s
        else:
            tt = self.tracking_time_s or self.gains.ti
            self.integral_pp_s += dt_s * (error_pp + (saturated - desired) / (self.gains.ki * tt))
