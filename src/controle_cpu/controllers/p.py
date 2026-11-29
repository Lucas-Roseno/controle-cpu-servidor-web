"""Controlador P (Integrante 2): projeto, análise e implementação discreta.

Controlador proporcional puro:

    C(s) = Kp,    [Kp] = req/pp.

Com G(s) = k/[(τ₁s+1)(τ₂s+1)] = 0,04/(6s² + 5s + 1), a equação característica
da malha fechada é

    6s² + 5s + (1 + 0,04Kp) = 0.

O sistema é de tipo 0 (G(0) finito): o erro em regime para degrau de
referência vale r/(1 + k·Kp) e nenhum Kp finito o anula. A rejeição de
perturbação aditiva na saída obedece à mesma lei, pois S(0) = 1/(1 + k·Kp).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ..model import ModelParameters


@dataclass(frozen=True)
class PGains:
    kp: float  # req/pp

    def __post_init__(self) -> None:
        if not math.isfinite(self.kp):
            raise ValueError("Kp deve ser finito.")
        if self.kp <= 0:
            raise ValueError("Kp deve ser positivo.")

    @property
    def numerator(self) -> NDArray[np.float64]:
        return np.array([self.kp], dtype=float)

    @property
    def denominator(self) -> NDArray[np.float64]:
        return np.array([1.0], dtype=float)


# --------------------------------------------------------------------------- projeto

def _plant_coefficients(p: ModelParameters) -> tuple[float, float, float]:
    """(a₂, a₁, k) de G(s) = k/(a₂s² + a₁s + 1). Aqui a₂ = 6, a₁ = 5."""
    return p.admission_time_s * p.cpu_time_s, p.admission_time_s + p.cpu_time_s, p.gain_pp_per_request


def natural_frequency(kp: float, p: ModelParameters | None = None) -> float:
    """ωₙ(Kp) = √[(1 + k·Kp)/a₂], em rad/s."""
    a2, _, k = _plant_coefficients(p or ModelParameters())
    return math.sqrt((1.0 + k * kp) / a2)


def damping_ratio(kp: float, p: ModelParameters | None = None) -> float:
    """ζ(Kp) = a₁/(2a₂·ωₙ). Cai monotonicamente com Kp; ζ = 1 em Kp = 1/0,96."""
    a2, a1, _ = _plant_coefficients(p or ModelParameters())
    return a1 / (2.0 * a2 * natural_frequency(kp, p))


def kp_critical_damping(p: ModelParameters | None = None) -> float:
    """Kp que torna o discriminante zero: ζ = 1. Dá Kp = (a₁² − 4a₂)/(4a₂·k) = 25/24 ≈ 1,0417."""
    a2, a1, k = _plant_coefficients(p or ModelParameters())
    return (a1 * a1 - 4.0 * a2) / (4.0 * a2 * k)


def kp_for_overshoot(overshoot_pct: float, p: ModelParameters | None = None) -> float:
    """Kp que impõe Mp exatamente igual a ``overshoot_pct`` (2ª ordem canônica)."""
    if not 0.0 < overshoot_pct < 100.0:
        raise ValueError("Sobressinal deve estar em (0, 100) %.")
    log_m = math.log(overshoot_pct / 100.0)
    zeta = -log_m / math.sqrt(math.pi * math.pi + log_m * log_m)
    a2, a1, k = _plant_coefficients(p or ModelParameters())
    wn = a1 / (2.0 * a2 * zeta)
    return (a2 * wn * wn - 1.0) / k


def kp_for_steady_state_error(error_pp: float, p: ModelParameters | None = None,
                              amplitude_pp: float | None = None) -> float:
    """Kp mínimo para |e∞| ≤ ``error_pp`` em degrau ``amplitude_pp`` (padrão 25 pp).

    e∞ = r/(1 + k·Kp) ≤ e_max  ⇒  Kp ≥ (r/e_max − 1)/k.
    Para r = 25 pp e e_max = 1 pp, Kp ≥ 600.
    """
    p = p or ModelParameters()
    r = p.reference_increment_pp if amplitude_pp is None else amplitude_pp
    if error_pp <= 0:
        raise ValueError("O erro máximo deve ser positivo.")
    return (abs(r) / error_pp - 1.0) / p.gain_pp_per_request


def max_kp_without_initial_saturation(p: ModelParameters | None = None) -> float:
    """Maior Kp com u(0⁺) = Kp·r ≤ 900: para r = 25 pp, Kp ≤ 36 req/pp."""
    p = p or ModelParameters()
    return (p.max_limit_requests - p.nominal_limit_requests) / p.reference_increment_pp


def steady_state_error_pp(kp: float, p: ModelParameters | None = None,
                          amplitude_pp: float | None = None) -> float:
    """e∞ = A/(1 + k·Kp) para degrau A (padrão: referência de 25 pp)."""
    p = p or ModelParameters()
    r = p.reference_increment_pp if amplitude_pp is None else amplitude_pp
    return r / (1.0 + p.gain_pp_per_request * kp)


# --------------------------------------------------------------------------- análise

def characteristic_polynomial(g: PGains, p: ModelParameters | None = None) -> NDArray[np.float64]:
    p = p or ModelParameters()
    return np.polyadd(np.polymul(g.denominator, p.denominator), np.polymul(g.numerator, p.numerator))


def closed_loop_poles(g: PGains, p: ModelParameters | None = None) -> NDArray[np.complex128]:
    poles = np.roots(characteristic_polynomial(g, p))
    return poles[np.lexsort((poles.imag, poles.real))]


def routh_first_column(g: PGains, p: ModelParameters | None = None) -> NDArray[np.float64]:
    """Primeira coluna de Routh de 6s² + 5s + (1 + 0,04Kp)."""
    a2, a1, k = _plant_coefficients(p or ModelParameters())
    return np.array([a2, a1, 1.0 + k * g.kp])


def is_stable(g: PGains, p: ModelParameters | None = None) -> bool:
    return bool(np.all(routh_first_column(g, p) > 0))


def dc_gain(g: PGains, p: ModelParameters | None = None) -> float:
    """T(0) = k·Kp/(1 + k·Kp): fração da referência alcançada em regime (malha tipo 0)."""
    loop = (p or ModelParameters()).gain_pp_per_request * g.kp
    return loop / (1.0 + loop)


# --------------------------------------------------------------------------- implementação

@dataclass
class DiscreteP:
    """P discreto. Sem estados internos: u[k] = Kp·e[k].

    Como não há integrador, não há windup; a saturação é tratada fora.
    O arredondamento do limite para inteiro é feito pelo simulador.
    """

    gains: PGains

    def reset(self) -> None:
        return None

    def command(self, error_pp: float, measured_pp: float, dt_s: float) -> float:
        return self.gains.kp * error_pp

    def commit(self, error_pp: float, desired: float, saturated: float, dt_s: float) -> None:
        return None


# Sintonia adotada. Critério (detalhado em docs/controladores/p.md):
#  1. Kp = 20 é o maior valor que mantém Mp ≤ 10% com folga, porque o limite
#     exato para esse requisito é Kp ≤ 49,58 (ζ ≥ 0,591);
#  2. com Kp = 20, o comando linear u(0⁺) = 500 (L_s = 800) fica dentro de
#     [300, 1.200], e não há saturação no cenário completo;
#  3. o erro de regime resultante é 25/(1 + 0,04·20) = 13,89 pp, o que viola
#     o requisito d; o item 24 demonstra que esse requisito é incompatível
#     com a. 300–1.200 na malha linear sem saturador.
ADOPTED_GAINS = PGains(kp=20.0)
CANDIDATE_GAINS = (
    ("Kp = 20 (adotado, Mp confortável)", PGains(kp=20.0)),
    ("Kp = 36 (limite do salto inicial, L_s = 1.200)", PGains(kp=36.0)),
    ("Kp = 49 (limite de Mp = 10%)", PGains(kp=49.0)),
    ("Kp = 600 (limite para erro ≤ 1 pp, inviável para L_s)", PGains(kp=600.0)),
)


def simular_adotado(t: NDArray[np.float64], p: ModelParameters | None = None):
    """Retorna ``(linear, restrito)`` do P adotado, para os gráficos comparativos (item 26).

    Contrato comum aos controladores: cada módulo em ``controllers`` pode expor uma função
    com este nome e esta assinatura; ``graficos_comparativos`` a procura.
    """
    from ..malha_fechada import simulate_constrained, simulate_linear

    p = p or ModelParameters()
    g = ADOPTED_GAINS
    return (simulate_linear(t, g.numerator, g.denominator, p),
            simulate_constrained(t, DiscreteP(g), p))
