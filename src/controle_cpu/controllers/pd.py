"""Controlador PD (Integrante 4): projeto e implementação com derivada filtrada.

O PD ideal, C(s) = Kp (1 + Td·s), é impróprio (grau do numerador maior que o do
denominador): não é implementável e amplifica ruído sem limite. Por isso o
projeto usa a derivada com filtro de primeira ordem, de constante Tf = Td/N:

    C(s) = Kp [1 + Td·s/(Tf·s + 1)] = Kp [(Td + Tf)·s + 1]/(Tf·s + 1).

Unidades: e em pp, u em requisições; Kp em req/pp, Td e Tf em s, N adimensional.
Ganho em alta frequência: C(∞) = Kp (1 + N).

Com G(s) = k/[(τ₁s + 1)(τ₂s + 1)], k = 0,04 pp/req, a equação característica é

    (Tf·s + 1)(τ₁s + 1)(τ₂s + 1) + k·Kp·[(Td + Tf)·s + 1] = 0.

Se o zero do PD, s = −1/(Td + Tf), cancela um polo da planta (−1/τ₂, por
exemplo), a malha de r para z fica de 2ª ordem:

    L(s) = k·Kp/[(τ₁s + 1)(Tf·s + 1)].

Sem integrador, a malha é do tipo 0: o erro de regime para degrau de referência
vale r/(1 + k·Kp) e, para degrau de perturbação na saída, d/(1 + k·Kp).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ..model import ModelParameters


@dataclass(frozen=True)
class PDGains:
    kp: float  # req/pp
    td: float  # s
    n: float   # N = Td/Tf (adimensional)

    def __post_init__(self) -> None:
        if not all(math.isfinite(x) for x in (self.kp, self.td, self.n)):
            raise ValueError("Ganhos devem ser finitos.")
        if self.kp <= 0 or self.td <= 0 or self.n <= 0:
            raise ValueError("Kp, Td e N devem ser positivos (PD com derivada filtrada).")

    @property
    def tf(self) -> float:
        """Constante de tempo do filtro derivativo, Tf = Td/N, em s."""
        return self.td / self.n

    @property
    def kd(self) -> float:
        """Ganho derivativo Kd = Kp·Td, em req·s/pp."""
        return self.kp * self.td

    @property
    def hf_gain(self) -> float:
        """C(∞) = Kp(1 + N): salto do comando por pp de salto no erro, em req/pp."""
        return self.kp * (1.0 + self.n)

    @property
    def zero(self) -> float:
        """Zero do controlador, em s⁻¹: s = −1/(Td + Tf)."""
        return -1.0 / (self.td + self.tf)

    @property
    def filter_pole(self) -> float:
        """Polo do filtro derivativo, em s⁻¹: s = −1/Tf = −N/Td."""
        return -1.0 / self.tf

    @property
    def numerator(self) -> NDArray[np.float64]:
        return np.array([self.kp * (self.td + self.tf), self.kp], dtype=float)

    @property
    def denominator(self) -> NDArray[np.float64]:
        return np.array([self.tf, 1.0], dtype=float)


# --------------------------------------------------------------------------- projeto

def cancellation_td(n: float, tau_s: float) -> float:
    """Td que põe o zero do PD em −1/τ: Td + Tf = τ ⇒ Td = τ·N/(N + 1)."""
    if n <= 0 or tau_s <= 0:
        raise ValueError("N e τ devem ser positivos.")
    return tau_s * n / (n + 1.0)


def cancelling_gains(kp: float, n: float, tau_s: float) -> PDGains:
    """PD cujo zero cancela o polo da planta de constante de tempo ``tau_s``."""
    return PDGains(kp=kp, td=cancellation_td(n, tau_s), n=n)


def reduced_second_order(g: PDGains, tau_remaining_s: float,
                         p: ModelParameters | None = None) -> tuple[float, float]:
    """(ωₙ, ζ) da malha de 2ª ordem que resta após o cancelamento exato.

    (τᵣ·s + 1)(Tf·s + 1) + k·Kp = 0  ⇒  ωₙ² = (1 + k·Kp)/(τᵣ·Tf),
    ζ = (τᵣ + Tf)/(2·√(τᵣ·Tf·(1 + k·Kp))). Vale só se o zero cancela o outro polo.
    """
    p = p or ModelParameters()
    c = 1.0 + p.gain_pp_per_request * g.kp
    a = tau_remaining_s * g.tf
    return math.sqrt(c / a), (tau_remaining_s + g.tf) / (2.0 * math.sqrt(a * c))


def steady_state_error_pp(kp: float, p: ModelParameters | None = None,
                          amplitude_pp: float | None = None) -> float:
    """e∞ = A/(1 + k·Kp) para degrau A na referência (padrão 25 pp) ou na perturbação."""
    p = p or ModelParameters()
    a = p.reference_increment_pp if amplitude_pp is None else amplitude_pp
    return a / (1.0 + p.gain_pp_per_request * kp)


def kp_required_for_error(e_max_pp: float, p: ModelParameters | None = None) -> float:
    """Kp mínimo para e∞ ≤ e_max: Kp ≥ (r/e_max − 1)/k. Para 1 pp, 600 req/pp."""
    p = p or ModelParameters()
    return (p.reference_increment_pp / e_max_pp - 1.0) / p.gain_pp_per_request


def max_hf_gain_for_limit(p: ModelParameters | None = None) -> float:
    """Maior C(∞) com u(0⁺) = C(∞)·r ≤ 900: 900/25 = 36 req/pp."""
    p = p or ModelParameters()
    return (p.max_limit_requests - p.nominal_limit_requests) / p.reference_increment_pp


def max_kp_without_saturation(n: float, p: ModelParameters | None = None) -> float:
    """Maior Kp para o qual o comando linear fica em [300, 1.200] em todo o cenário.

    Duas condições (o comando é monotônico entre os saltos, verificado por simulação):

    - salto da referência em t = 0: 25·Kp(1 + N) ≤ 900;
    - salto da perturbação em t = 45 s (erro cai 8 pp, comando cai 8·Kp(1 + N)):
      u(45⁻) − 8·Kp(1 + N) ≥ 0 com u(45⁻) = 25·Kp/(1 + k·Kp)
      ⇒ Kp ≤ [25/(8(1 + N)) − 1]/k.
    """
    p = p or ModelParameters()
    from_reference = max_hf_gain_for_limit(p) / (1.0 + n)
    ratio = p.reference_increment_pp / (p.disturbance_pp * (1.0 + n))
    from_disturbance = (ratio - 1.0) / p.gain_pp_per_request
    return max(0.0, min(from_reference, from_disturbance))


# --------------------------------------------------------------------------- análise

def characteristic_polynomial(g: PDGains, p: ModelParameters | None = None) -> NDArray[np.float64]:
    p = p or ModelParameters()
    return np.polyadd(np.polymul(g.denominator, p.denominator), np.polymul(g.numerator, p.numerator))


def closed_loop_poles(g: PDGains, p: ModelParameters | None = None) -> NDArray[np.complex128]:
    poles = np.roots(characteristic_polynomial(g, p))
    return poles[np.lexsort((poles.imag, poles.real))]


def routh_first_column(g: PDGains, p: ModelParameters | None = None) -> NDArray[np.float64]:
    """Primeira coluna de Routh de a₃s³ + a₂s² + a₁s + a₀ (equação característica)."""
    a3, a2, a1, a0 = characteristic_polynomial(g, p)
    return np.array([a3, a2, (a2 * a1 - a3 * a0) / a2, a0])


def is_stable(g: PDGains, p: ModelParameters | None = None) -> bool:
    return bool(np.all(routh_first_column(g, p) > 0))


# --------------------------------------------------------------------------- implementação

@dataclass
class DiscretePD:
    """PD discreto com derivada filtrada (Euler regressivo).

    u[k] = Kp·e[k] + D[k],   D[k] = (Tf·D[k−1] + Kd·(e[k] − e[k−1]))/(Tf + Ts).

    O Euler regressivo é estável para qualquer Ts e reduz o ganho de alta
    frequência para Kp(1 + Td/(Tf + Ts)), menor que o Kp(1 + N) contínuo.
    Condição inicial: e[−1] = 0 e D[−1] = 0, coerente com o estado nulo da planta.

    Não há integrador, logo não há windup: o estado derivativo segue o erro, e
    não o comando saturado. O arredondamento do limite é feito pelo simulador.
    """

    gains: PDGains
    derivative_pp: float = 0.0   # D[k−1], em req
    previous_error_pp: float = 0.0

    def reset(self) -> None:
        self.derivative_pp = 0.0
        self.previous_error_pp = 0.0

    def _derivative_term(self, error_pp: float, dt_s: float) -> float:
        g = self.gains
        return (g.tf * self.derivative_pp + g.kd * (error_pp - self.previous_error_pp)) / (g.tf + dt_s)

    def command(self, error_pp: float, measured_pp: float, dt_s: float) -> float:
        return self.gains.kp * error_pp + self._derivative_term(error_pp, dt_s)

    def commit(self, error_pp: float, desired: float, saturated: float, dt_s: float) -> None:
        self.derivative_pp = self._derivative_term(error_pp, dt_s)
        self.previous_error_pp = error_pp


# Sintonia adotada. Critério (detalhado em docs/controladores/pd.md):
#  1. o zero do PD cancela o polo lento −1/τ₂ (Td + Tf = 3 s), o que deixa a malha
#     de r para z com 2ª ordem exata;
#  2. N = 1: para N > 2,1 nenhum Kp mantém o comando linear em [300, 1.200] no
#     cenário completo (ver ``max_kp_without_saturation``), por causa do salto de
#     8·Kp(1 + N) req que a perturbação provoca em t = 45 s;
#  3. Kp = 12 req/pp, abaixo do máximo de 14,06 req/pp que vale para N = 1.
ADOPTED_GAINS = PDGains(kp=12.0, td=1.5, n=1.0)
DESIGN_CANCELLED_TAU_S = 3.0


def simular_adotado(t: NDArray[np.float64], p: ModelParameters | None = None):
    """Retorna ``(linear, restrito)`` do PD adotado, para os gráficos comparativos (item 26).

    Contrato comum aos controladores: cada módulo em ``controllers`` pode expor uma função
    com este nome e esta assinatura; ``graficos_comparativos`` a procura.
    """
    from ..malha_fechada import simulate_constrained, simulate_linear

    p = p or ModelParameters()
    g = ADOPTED_GAINS
    return (simulate_linear(t, g.numerator, g.denominator, p),
            simulate_constrained(t, DiscretePD(g), p))
