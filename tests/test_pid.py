"""Oráculos independentes para o PID do cenário teórico."""

import numpy as np
import pytest

from controle_cpu.controllers.pid import (
    ADOPTED_GAINS,
    DESIGN_HIGH_FREQ_GAIN,
    DESIGN_SIGMA,
    DESIGN_THIRD_POLE,
    DESIGN_ZETA,
    DiscretePID,
    PIDGains,
    actuator_time_bound,
    filter_time_for_kick,
    ideal_pole_placement,
    simular_adotado,
)
from controle_cpu.malha_fechada import loop_polynomials, simulate_constrained
from controle_cpu.metricas import performance_summary, stability_margins
from controle_cpu.model import ModelParameters, make_time_grid


def test_filtered_characteristic_and_ideal_pole_placement():
    p = ModelParameters()
    g = ADOPTED_GAINS
    assert np.allclose(g.numerator, [42.5, 35, 7.2])
    assert np.allclose(g.denominator, [1.25, 1, 0])
    assert np.allclose(loop_polynomials(g.numerator, g.denominator, p)["char"],
                       [7.5, 12.25, 7.95, 2.4, 0.288])
    # Projeto direto: polos ideais escolhidos → ganhos exatos.
    assert ideal_pole_placement(DESIGN_SIGMA, DESIGN_ZETA, DESIGN_THIRD_POLE) == pytest.approx((g.kp, g.ki, g.kd))
    ideal = np.roots([6, 5 + 0.04 * g.kd, 1 + 0.04 * g.kp, 0.04 * g.ki])
    assert np.allclose(ideal.real, -0.3)
    assert filter_time_for_kick(g.kp, g.kd, DESIGN_HIGH_FREQ_GAIN) == pytest.approx(g.tf)
    assert np.all(np.roots(loop_polynomials(g.numerator, g.denominator, p)["char"]).real < 0)


def test_derivative_kick_respects_actuator():
    p = ModelParameters()
    t = make_time_grid(p)
    g = ADOPTED_GAINS
    linear, _ = simular_adotado(t, p)
    assert linear.requested_increment_requests[0] == pytest.approx(25 * (g.kp + g.kd / g.tf))
    assert 25 * (g.kp + g.kd / g.tf) <= 900


def test_actuator_time_bound_matches_open_loop_saturated_step():
    p = ModelParameters()
    for fraction in (0.1, 0.9, 0.98):
        tb = actuator_time_bound(fraction, p)
        y = 36 * (1 + 2 * np.exp(-tb / 2) - 3 * np.exp(-tb / 3))
        assert y == pytest.approx(25 * fraction)
    assert actuator_time_bound(0.98, p) == pytest.approx(5.8505, abs=1e-3)
    # Nenhum controlador adotado pode ser mais rápido que o limite físico.
    t = make_time_grid(p)
    for run in simular_adotado(t, p):
        s = performance_summary(t, run.measured_cpu_increment_pp, run.desired_increment_requests,
                                run.requested_increment_requests, p, 25)
        assert s["tempo_acomodacao_s"] > actuator_time_bound(0.98, p)


def test_nominal_pid_meets_all_requirements_in_both_models():
    p = ModelParameters()
    t = make_time_grid(p)
    g = ADOPTED_GAINS
    poly = loop_polynomials(g.numerator, g.denominator, p)
    assert stability_margins(poly["L_num"], poly["L_den"]).phase_margin_deg >= 45
    for run in simular_adotado(t, p):
        summary = performance_summary(t, run.measured_cpu_increment_pp,
                                      run.desired_increment_requests, run.requested_increment_requests, p, 25)
        assert summary["tempo_subida_s"] <= 8
        assert summary["tempo_acomodacao_s"] <= 18
        assert summary["sobressinal_pct"] <= 10
        assert abs(summary["erro_regime_pp"]) <= 1
        assert summary["limite_aplicado_min_req"] >= 300
        assert summary["limite_aplicado_max_req"] <= 1200
        assert summary["recuperacao_perturbacao_s"] < 18
        assert summary["saturou"] is False


def test_anti_windup_recovers_after_unreachable_reference():
    p = ModelParameters()
    t = make_time_grid(p)
    reference = np.where(t < 30, 40.0, 25.0)
    controlled = simulate_constrained(t, DiscretePID(ADOPTED_GAINS, "conditional"), p,
                                      reference_pp=reference)
    wound = simulate_constrained(t, DiscretePID(ADOPTED_GAINS, "none"), p,
                                 reference_pp=reference)
    assert controlled.desired_increment_requests.max() > 900
    assert controlled.requested_limit_requests.max() <= 1200
    at_40 = np.searchsorted(t, 40)
    assert abs(controlled.measured_cpu_percent[at_40] - 65) < abs(wound.measured_cpu_percent[at_40] - 65)


@pytest.mark.parametrize("values", [(0, 1, 1, 1), (1, 0, 1, 1), (1, 1, 1, 0), (1, 1, float("nan"), 1)])
def test_invalid_gains_rejected(values):
    with pytest.raises(ValueError):
        PIDGains(*values)
