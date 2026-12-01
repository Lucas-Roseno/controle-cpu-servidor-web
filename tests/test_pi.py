import math

import numpy as np
import pytest

from controle_cpu import ModelParameters, make_time_grid
from controle_cpu.controllers.pi import (
    ADOPTED_GAINS,
    DESIGN_SIGMA,
    DESIGN_ZETA,
    DiscretePI,
    PIGains,
    characteristic_polynomial,
    closed_loop_poles,
    is_stable,
    ki_stability_limit,
    pole_placement_gains,
    routh_first_column,
)
from controle_cpu.malha_fechada import loop_polynomials, simulate_constrained, simulate_linear
from controle_cpu.metricas import performance_summary, stability_margins

P = ModelParameters()
T = make_time_grid(P)


def linear_summary(g: PIGains) -> dict:
    res = simulate_linear(T, g.numerator, g.denominator, P)
    return performance_summary(T, res.measured_cpu_increment_pp, res.desired_increment_requests,
                               res.requested_increment_requests, P, 25.0)


def test_characteristic_equation_and_fixed_pole_sum():
    assert np.allclose(characteristic_polynomial(ADOPTED_GAINS), [6, 5, 1.96, 0.256])
    for kp, ki in [(1, 0.1), (24, 6.4), (80, 30)]:
        assert closed_loop_poles(PIGains(kp, ki)).sum().real == pytest.approx(-5 / 6)


def test_pole_placement_matches_desired_polynomial():
    g = pole_placement_gains(0.7)
    poles = closed_loop_poles(g)
    assert np.allclose(poles.real, -5 / 18)
    pair = poles[np.abs(poles.imag) > 1e-9][0]
    assert -pair.real / abs(pair) == pytest.approx(0.7)
    assert g.kp == pytest.approx(21.7687, abs=1e-4)
    assert g.ki == pytest.approx(6.5613, abs=1e-4)


def test_adopted_design_rounds_sigma_030_allocation():
    g = pole_placement_gains(DESIGN_ZETA, sigma=DESIGN_SIGMA)
    poles = closed_loop_poles(g)
    assert np.allclose(sorted(poles.real), [-0.3, -0.3, -(5 / 6 - 0.6)])
    assert g.kp == pytest.approx(23.551, abs=1e-3)
    assert g.ki == pytest.approx(6.4286, abs=1e-4)
    assert abs(ADOPTED_GAINS.kp - g.kp) < 0.5 and abs(ADOPTED_GAINS.ki - g.ki) < 0.05


def test_settling_is_not_bounded_by_slowest_pole_envelope():
    # O polo real fica em −0,225 (mais lento que 5/18), mas a acomodação de 2% é menor que 4/(5/18).
    slowest = -closed_loop_poles(ADOPTED_GAINS).real.max()
    assert slowest < 5 / 18
    assert linear_summary(ADOPTED_GAINS)["tempo_acomodacao_s"] < 4 / (5 / 18) * 0.65


def test_sigma_quarter_is_cancellation_of_slow_pole():
    g = pole_placement_gains(0.7, sigma=0.25)
    assert g.ti == pytest.approx(3.0)


def test_routh_limit_matches_root_location():
    kp = 22.0
    limit = ki_stability_limit(kp)
    assert limit == pytest.approx((1 + 0.04 * kp) / 0.048)
    assert is_stable(PIGains(kp, 0.99 * limit))
    assert not is_stable(PIGains(kp, 1.01 * limit))
    assert np.max(closed_loop_poles(PIGains(kp, 1.01 * limit)).real) > 0
    assert np.all(routh_first_column(ADOPTED_GAINS) > 0)


def test_adopted_pi_meets_requirements_in_linear_model():
    s = linear_summary(ADOPTED_GAINS)
    assert s["tempo_subida_s"] <= 8
    assert s["tempo_acomodacao_s"] <= 18
    assert s["sobressinal_pct"] <= 10
    assert abs(s["erro_regime_pp"]) <= 1
    assert abs(s["erro_final_pp"]) < 1e-2  # integral rejeita a perturbação
    assert s["pico_perturbacao_pp"] == pytest.approx(8.0, abs=1e-3)  # S(∞) = 1
    assert 300 <= s["limite_solicitado_min_req"] and s["limite_solicitado_max_req"] <= 1200


def test_margins_of_adopted_pi():
    poly = loop_polynomials(ADOPTED_GAINS.numerator, ADOPTED_GAINS.denominator, P)
    m = stability_margins(poly["L_num"], poly["L_den"])
    assert math.isinf(m.gain_margin)
    assert m.phase_margin_deg == pytest.approx(69.63, abs=0.05)
    assert m.phase_margin_deg >= 45


def test_linear_simulation_matches_steady_state_commands():
    res = simulate_linear(T, ADOPTED_GAINS.numerator, ADOPTED_GAINS.denominator, P)
    before = np.searchsorted(T, 45) - 1
    assert res.requested_increment_requests[0] == pytest.approx(24 * 25)
    assert res.requested_increment_requests[before] == pytest.approx(625, abs=0.1)
    assert res.requested_increment_requests[-1] == pytest.approx(425, abs=0.1)
    assert res.measured_cpu_percent[-1] == pytest.approx(65, abs=1e-2)


def test_constrained_simulation_without_active_limits_tracks_linear():
    lin = simulate_linear(T, ADOPTED_GAINS.numerator, ADOPTED_GAINS.denominator, P)
    con = simulate_constrained(T, DiscretePI(ADOPTED_GAINS), P, saturate=True, integer_limit=True)
    assert np.max(np.abs(con.measured_cpu_percent - lin.measured_cpu_percent)) < 0.25
    assert np.allclose(con.requested_limit_requests, np.round(con.requested_limit_requests))
    assert con.requested_limit_requests.min() >= 300 and con.requested_limit_requests.max() <= 1200


def test_anti_windup_reduces_overshoot_when_saturated():
    aggressive = PIGains(55.0, 16.0)
    overshoot = {}
    for mode in ("nenhum", "condicional", "retrocalculo"):
        res = simulate_constrained(T, DiscretePI(aggressive, mode), P)
        assert res.requested_limit_requests.max() <= 1200
        s = performance_summary(T, res.measured_cpu_increment_pp, res.desired_increment_requests,
                                res.requested_increment_requests, P)
        assert s["saturou"]
        overshoot[mode] = s["sobressinal_pct"]
    assert overshoot["condicional"] < overshoot["retrocalculo"] < overshoot["nenhum"]


def test_invalid_design_inputs_are_rejected():
    with pytest.raises(ValueError):
        pole_placement_gains(0.7, sigma=0.5)
    with pytest.raises(ValueError):
        DiscretePI(ADOPTED_GAINS, anti_windup="outro")
