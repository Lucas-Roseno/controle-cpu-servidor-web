"""Métricas comuns para comparar P, PI, PD e PID (itens 20, 21, 23 e 25).

Convenções, iguais para todos os controladores:

- Seguimento da referência: avaliado em [0, 45) s, antes da perturbação.
  O tempo de subida vai de 10% a 90% do valor final. A faixa de acomodação
  é de 2% do valor final, e o sobressinal é medido em relação a ele, como
  no ``stepinfo`` do MATLAB. O erro em regime é ``r - valor_final``.
- Rejeição da perturbação: avaliada em [45, 90] s. A recuperação é o tempo
  após 45 s até a saída medida voltar, em definitivo, à faixa de ±2% da
  referência incremental (±0,5 pp em torno de 65%).
- Margens: calculadas numericamente em L(jω) = C(jω)G(jω). Uma margem de
  ganho infinita indica que a fase nunca cruza -180°.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import brentq

from .model import ModelParameters

SETTLING_FRACTION = 0.02


@dataclass(frozen=True)
class StepMetrics:
    rise_time_s: float
    settling_time_s: float
    overshoot_pct: float
    peak_pp: float
    final_value_pp: float
    steady_state_error_pp: float


@dataclass(frozen=True)
class DisturbanceMetrics:
    peak_deviation_pp: float
    recovery_time_s: float
    final_error_pp: float


@dataclass(frozen=True)
class Margins:
    gain_margin: float
    gain_margin_db: float
    phase_margin_deg: float
    gain_crossover_rad_s: float
    phase_crossover_rad_s: float


def _first_crossing(t: NDArray, y: NDArray, level: float) -> float:
    """Primeiro instante em que y atinge ``level`` subindo, com interpolação."""
    hits = np.nonzero(y >= level)[0]
    if hits.size == 0:
        return math.nan
    i = int(hits[0])
    if i == 0:
        return float(t[0])
    return float(t[i - 1] + (level - y[i - 1]) * (t[i] - t[i - 1]) / (y[i] - y[i - 1]))


def _last_exit(t: NDArray, deviation: NDArray, band: float) -> float:
    """Instante a partir do qual |deviation| <= band até o fim da janela.

    Retorna NaN se o sinal termina fora da faixa (não acomodou na janela).
    """
    outside = np.abs(deviation) > band
    if outside[-1]:
        return math.nan
    idx = np.nonzero(outside)[0]
    if idx.size == 0:
        return float(t[0])
    i = int(idx[-1])
    a, b = abs(deviation[i]), abs(deviation[i + 1])
    return float(t[i] + (a - band) * (t[i + 1] - t[i]) / (a - b))


def step_metrics(
    time_s: ArrayLike,
    response: ArrayLike,
    reference: float,
    final_value: float | None = None,
) -> StepMetrics:
    """Indicadores de resposta ao degrau para um sinal que parte de zero.

    ``final_value`` deve ser o valor de regime teórico (por exemplo, T(0)·r)
    quando conhecido; caso contrário, usa-se a última amostra da janela.
    """
    t = np.asarray(time_s, dtype=float)
    y = np.asarray(response, dtype=float)
    final = float(y[-1] if final_value is None else final_value)
    if not np.all(np.isfinite(y)) or final == 0:
        nan = math.nan
        return StepMetrics(nan, nan, nan, nan, final, reference - final)
    sign = math.copysign(1.0, final)
    ys, fs = y * sign, abs(final)
    rise = _first_crossing(t, ys, 0.9 * fs) - _first_crossing(t, ys, 0.1 * fs)
    settling = _last_exit(t, ys - fs, SETTLING_FRACTION * fs)
    overshoot = float(max(0.0, (ys.max() - fs) / fs * 100.0))
    return StepMetrics(rise, settling, overshoot, float(y[np.argmax(ys)]), final, reference - final)


def disturbance_metrics(
    time_s: ArrayLike,
    measured_pp: ArrayLike,
    reference_pp: float,
    onset_s: float,
) -> DisturbanceMetrics:
    """Pico de desvio, tempo de recuperação e erro final após a perturbação."""
    t = np.asarray(time_s, dtype=float)
    z = np.asarray(measured_pp, dtype=float)
    mask = t >= onset_s
    tw, error = t[mask], reference_pp - z[mask]
    peak = float(-error[np.argmax(np.abs(error))])
    band = SETTLING_FRACTION * abs(reference_pp)
    recovery = _last_exit(tw, error, band) - onset_s
    return DisturbanceMetrics(peak, recovery, float(error[-1]))


def _frequency_response(num: NDArray, den: NDArray, w: NDArray | float) -> NDArray:
    s = 1j * np.asarray(w, dtype=float)
    return np.polyval(num, s) / np.polyval(den, s)


def stability_margins(
    num: ArrayLike,
    den: ArrayLike,
    w_min: float = 1e-4,
    w_max: float = 1e3,
    points: int = 40_000,
) -> Margins:
    """Margens de ganho e de fase de L(s) = num/den, por varredura e refinamento.

    Havendo vários cruzamentos, retorna as menores margens (casos críticos).
    """
    num, den = np.atleast_1d(np.asarray(num, float)), np.atleast_1d(np.asarray(den, float))
    logw = np.linspace(math.log10(w_min), math.log10(w_max), points)
    response = _frequency_response(num, den, 10**logw)
    log_mag = np.log(np.abs(response))
    phase = np.unwrap(np.angle(response))

    def unwrapped_phase(x: float, i: int) -> float:
        value = float(np.angle(_frequency_response(num, den, 10**x)))
        return value + 2 * math.pi * round((phase[i] - value) / (2 * math.pi))

    pm, wgc = math.inf, math.nan
    for i in np.nonzero(np.diff(np.sign(log_mag)) != 0)[0]:
        x = brentq(lambda v: math.log(abs(_frequency_response(num, den, 10**v))), logw[i], logw[i + 1])
        candidate = math.degrees(unwrapped_phase(x, int(i))) + 180.0
        candidate = (candidate + 180.0) % 360.0 - 180.0
        if abs(candidate) < abs(pm):
            pm, wgc = candidate, 10**x

    gm, wpc = math.inf, math.nan
    branch = np.floor((phase + math.pi) / (2 * math.pi))
    for i in np.nonzero(np.diff(branch) != 0)[0]:
        target = -math.pi + 2 * math.pi * max(branch[i], branch[i + 1])
        x = brentq(lambda v: unwrapped_phase(v, int(i)) - target, logw[i], logw[i + 1])
        candidate = 1.0 / abs(_frequency_response(num, den, 10**x))
        if candidate < gm:
            gm, wpc = candidate, 10**x

    gm_db = math.inf if math.isinf(gm) else 20 * math.log10(gm)
    return Margins(gm, gm_db, pm, wgc, wpc)


def performance_summary(
    time_s: ArrayLike,
    measured_pp: ArrayLike,
    desired_command: ArrayLike,
    applied_command: ArrayLike,
    parameters: ModelParameters | None = None,
    final_value: float | None = None,
) -> dict[str, float | bool]:
    """Resumo usado na tabela do item 25, a partir de séries de uma simulação.

    ``desired_command`` é a saída do controlador antes de saturar/arredondar;
    ``applied_command`` é o que chega à planta. No modelo linear, ambos coincidem.
    """
    p = parameters or ModelParameters()
    t = np.asarray(time_s, float)
    z = np.asarray(measured_pp, float)
    v = np.asarray(desired_command, float)
    u = np.asarray(applied_command, float)
    r = p.reference_increment_pp
    before = t < p.disturbance_start_s
    if final_value is None:
        final_value = float(z[before][-1])
    step = step_metrics(t[before], z[before], r, final_value)
    dist = disturbance_metrics(t, z, r, p.disturbance_start_s)
    low, high = p.min_limit_requests - p.nominal_limit_requests, p.max_limit_requests - p.nominal_limit_requests
    saturated = (v > high + 1e-9) | (v < low - 1e-9)
    return {
        "tempo_subida_s": step.rise_time_s,
        "tempo_acomodacao_s": step.settling_time_s,
        "sobressinal_pct": step.overshoot_pct,
        "valor_final_pp": step.final_value_pp,
        "erro_regime_pp": step.steady_state_error_pp,
        "erro_antes_perturbacao_pp": float(r - z[before][-1]),
        "pico_perturbacao_pp": dist.peak_deviation_pp,
        "recuperacao_perturbacao_s": dist.recovery_time_s,
        "erro_final_pp": dist.final_error_pp,
        "cpu_max_pct": float(p.nominal_cpu_percent + z.max()),
        "u_solicitado_max_req": float(v.max()),
        "u_solicitado_min_req": float(v.min()),
        "limite_solicitado_max_req": float(p.nominal_limit_requests + v.max()),
        "limite_solicitado_min_req": float(p.nominal_limit_requests + v.min()),
        "limite_aplicado_max_req": float(p.nominal_limit_requests + u.max()),
        "limite_aplicado_min_req": float(p.nominal_limit_requests + u.min()),
        "saturou": bool(saturated.any()),
        "fracao_tempo_saturado": float(saturated.mean()),
    }


def as_dict(metrics: StepMetrics | DisturbanceMetrics | Margins) -> dict[str, float]:
    return asdict(metrics)
