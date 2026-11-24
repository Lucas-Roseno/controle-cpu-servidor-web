import math

import numpy as np
import pytest
from scipy import signal

from controle_cpu import ModelParameters, make_time_grid
from controle_cpu.controllers.pd import (
    ADOPTED_GAINS,
    DiscretePD,
    PDGains,
    cancelling_gains,
    cancellation_td,
    characteristic_polynomial,
    closed_loop_poles,
    is_stable,
    kp_required_for_error,
    max_hf_gain_for_limit,
    max_kp_without_saturation,
    reduced_second_order,
    routh_first_column,
    steady_state_error_pp,
)
from controle_cpu.malha_fechada import loop_polynomials, simulate_constrained, simulate_linear
from controle_cpu.metricas import performance_summary, stability_margins

P = ModelParameters()
T = make_time_grid(P)


def dc_final(g: PDGains) -> float:
    loop = P.gain_pp_per_request * g.kp
    return P.reference_increment_pp * loop / (1 + loop)


def linear_summary(g: PDGains) -> dict:
    res = simulate_linear(T, g.numerator, g.denominator, P)
    return performance_summary(T, res.measured_cpu_increment_pp, res.desired_increment_requests,
                               res.requested_increment_requests, P, dc_final(g))


def test_controller_structure_and_units():
    g = ADOPTED_GAINS
    assert g.tf == pytest.approx(1.5)
    assert g.kd == pytest.approx(18.0)
    assert g.hf_gain == pytest.approx(24.0)
    assert g.zero == pytest.approx(-1 / 3)
    assert g.filter_pole == pytest.approx(-2 / 3)
    # C(s) = 12(3s + 1)/(1,5s + 1)
    assert np.allclose(g.numerator, [36.0, 12.0]) and np.allclose(g.denominator, [1.5, 1.0])


def test_characteristic_equation_poles_and_routh():
    g = ADOPTED_GAINS
    assert np.allclose(characteristic_polynomial(g), [9.0, 13.5, 7.94, 1.48])
    poles = closed_loop_poles(g)
    assert np.any(np.isclose(poles, -1 / 3))  # polo cancelado, ainda presente na equação
    pair = poles[np.abs(poles.imag) > 1e-9][0]
    assert pair.real == pytest.approx(-0.5833, abs=1e-4) and abs(pair.imag) == pytest.approx(0.3912, abs=1e-4)
    assert np.all(routh_first_column(g) > 0) and is_stable(g)


def test_cancellation_gives_second_order_loop():
    g = cancelling_gains(12.0, 1.0, 3.0)
    assert g.td == pytest.approx(cancellation_td(1.0, 3.0)) == pytest.approx(1.5)
    wn, zeta = reduced_second_order(g, tau_remaining_s=2.0)
    assert wn == pytest.approx(0.7024, abs=1e-4) and zeta == pytest.approx(0.8305, abs=1e-4)
    pair = closed_loop_poles(g)[np.abs(closed_loop_poles(g).imag) > 1e-9][0]
    assert -pair.real / abs(pair) == pytest.approx(zeta)
    assert abs(pair) == pytest.approx(wn)


def test_type_zero_loop_steady_state_error_and_required_gain():
    g = ADOPTED_GAINS
    assert steady_state_error_pp(g.kp) == pytest.approx(25 / 1.48)
    assert steady_state_error_pp(g.kp, amplitude_pp=8.0) == pytest.approx(8 / 1.48)
    assert kp_required_for_error(1.0) == pytest.approx(600.0)
    s = linear_summary(g)
    assert s["erro_regime_pp"] == pytest.approx(25 / 1.48, rel=1e-6)
    assert s["valor_final_pp"] == pytest.approx(25 * 0.48 / 1.48, rel=1e-6)
    # Nenhum Kp que respeite o salto inicial de 900 req chega perto de 1 pp.
    assert steady_state_error_pp(max_hf_gain_for_limit()) > 10.0


def test_adopted_pd_meets_all_requirements_except_steady_state_error():
    s = linear_summary(ADOPTED_GAINS)
    assert s["tempo_subida_s"] <= 8
    assert s["tempo_acomodacao_s"] <= 18
    assert s["sobressinal_pct"] <= 10
    assert abs(s["erro_regime_pp"]) > 1            # requisito d NÃO é atendido
    assert 300 <= s["limite_solicitado_min_req"] and s["limite_solicitado_max_req"] <= 1200
    assert not s["saturou"]
    assert math.isnan(s["recuperacao_perturbacao_s"])   # CPU nunca volta a 65 ± 0,5%


def test_margins_are_infinite_because_loop_gain_stays_below_one():
    g = ADOPTED_GAINS
    poly = loop_polynomials(g.numerator, g.denominator, P)
    m = stability_margins(poly["L_num"], poly["L_den"])
    assert math.isinf(m.gain_margin) and math.isinf(m.phase_margin_deg)
    w = np.logspace(-4, 3, 2000)
    magnitude = np.abs(np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w))
    assert magnitude.max() == pytest.approx(P.gain_pp_per_request * g.kp, rel=1e-3) and magnitude.max() < 1


def test_command_jumps_match_high_frequency_gain():
    g = ADOPTED_GAINS
    res = simulate_linear(T, g.numerator, g.denominator, P)
    k45 = int(round(45 / 0.1))
    assert res.requested_increment_requests[0] == pytest.approx(25 * g.hf_gain)
    pre = res.requested_increment_requests[k45 - 1]
    assert pre == pytest.approx(25 * g.kp / (1 + 0.04 * g.kp), abs=1e-3)
    assert res.requested_increment_requests[k45] == pytest.approx(pre - 8 * g.hf_gain, abs=1e-3)


def test_max_kp_without_saturation_is_tight():
    assert max_hf_gain_for_limit() == pytest.approx(36.0)
    kp = max_kp_without_saturation(1.0)
    assert kp == pytest.approx((25 / 16 - 1) / 0.04)
    inside = linear_summary(cancelling_gains(0.99 * kp, 1.0, 3.0))
    outside = linear_summary(cancelling_gains(1.05 * kp, 1.0, 3.0))
    assert inside["limite_solicitado_min_req"] >= 300 and inside["limite_solicitado_max_req"] <= 1200
    assert outside["limite_solicitado_min_req"] < 300
    assert max_kp_without_saturation(5.0) == 0.0   # N alto não cabe, para nenhum Kp


def test_large_n_violates_limits_in_linear_model_and_saturates_when_constrained():
    g = cancelling_gains(12.0, 10.0, 3.0)
    s = linear_summary(g)
    assert s["limite_solicitado_max_req"] > 1200 and s["limite_solicitado_min_req"] < 300
    con = simulate_constrained(T, DiscretePD(g), P)
    assert con.requested_limit_requests.max() <= 1200 and con.requested_limit_requests.min() >= 300
    assert performance_summary(T, con.measured_cpu_increment_pp, con.desired_increment_requests,
                               con.requested_increment_requests, P)["saturou"]


def test_discrete_pd_matches_backward_euler_formula():
    g = ADOPTED_GAINS
    pd = DiscretePD(g)
    e, dt = 25.0, 0.1
    expected = g.kp * e + g.kd * e / (g.tf + dt)        # primeira amostra, e[−1] = 0, D[−1] = 0
    assert pd.command(e, 0.0, dt) == pytest.approx(expected)
    assert pd.command(e, 0.0, dt) == pytest.approx(expected)  # command() não altera o estado
    pd.commit(e, expected, expected, dt)
    d1 = g.kd * e / (g.tf + dt)
    assert pd.command(e, 0.0, dt) == pytest.approx(g.kp * e + g.tf * d1 / (g.tf + dt))  # erro constante: D decai
    pd.reset()
    assert pd.command(e, 0.0, dt) == pytest.approx(expected)


def test_constrained_simulation_without_active_limits_tracks_linear():
    g = ADOPTED_GAINS
    lin = simulate_linear(T, g.numerator, g.denominator, P)
    con = simulate_constrained(T, DiscretePD(g), P, saturate=True, integer_limit=True)
    assert np.max(np.abs(con.measured_cpu_percent - lin.measured_cpu_percent)) < 0.1
    assert np.allclose(con.requested_limit_requests, np.round(con.requested_limit_requests))
    assert con.requested_limit_requests.min() >= 300 and con.requested_limit_requests.max() <= 1200
    # arredondar para inteiro muda a CPU em no máximo ~0,02 pp (0,5 req · 0,04 pp/req)
    real = simulate_constrained(T, DiscretePD(g), P, saturate=True, integer_limit=False)
    assert np.max(np.abs(con.measured_cpu_percent - real.measured_cpu_percent)) < 0.03


def test_update_period_degrades_overshoot_but_keeps_requirements_up_to_one_second():
    g = ADOPTED_GAINS
    overshoot = []
    for ts in (0.1, 0.5, 1.0, 2.0):
        res = simulate_constrained(T, DiscretePD(g), P, saturate=False, integer_limit=False, update_period_s=ts)
        s = performance_summary(T, res.measured_cpu_increment_pp, res.desired_increment_requests,
                                res.requested_increment_requests, P)
        overshoot.append(s["sobressinal_pct"])
        if ts <= 1.0:
            assert s["tempo_acomodacao_s"] <= 18 and s["sobressinal_pct"] <= 10
    assert overshoot == sorted(overshoot)


def test_invalid_design_inputs_are_rejected():
    with pytest.raises(ValueError):
        PDGains(kp=0.0, td=1.5, n=1.0)
    with pytest.raises(ValueError):
        PDGains(kp=12.0, td=-1.0, n=1.0)
    with pytest.raises(ValueError):
        PDGains(kp=12.0, td=1.5, n=math.inf)   # N → ∞ é o PD ideal, impróprio
    with pytest.raises(ValueError):
        cancellation_td(0.0, 3.0)


def test_output_disturbance_matches_reduced_second_order_transfer():
    """The cancelled plant pole is absent from S as well as T (zero state)."""
    g = ADOPTED_GAINS
    disturbance = np.where(T >= P.disturbance_start_s, P.disturbance_pp, 0.0)
    full = simulate_linear(T, g.numerator, g.denominator, P,
                           reference_pp=np.zeros_like(T), disturbance_pp=disturbance)
    _, reduced, _ = signal.lsim(([3.0, 3.5, 1.0], [3.0, 3.5, 1.48]),
                                disturbance, T, interp=False)
    np.testing.assert_allclose(full.measured_cpu_increment_pp, reduced, atol=1e-10)


def test_saturated_pd_can_have_sub_one_pp_error_with_large_gain():
    """No-saturation gain bounds do not prove impossibility with a limiter."""
    t = make_time_grid(P, sample_s=0.01)
    g = PDGains(kp=650.0, td=1.5, n=1.0)
    res = simulate_constrained(t, DiscretePD(g), P)
    before = (t >= 40.0) & (t < P.disturbance_start_s)
    after = t >= 85.0
    error = P.reference_increment_pp - res.measured_cpu_increment_pp
    assert np.max(np.abs(error[before])) < 1.0
    assert np.max(np.abs(error[after])) < 1.0
    assert res.desired_increment_requests.max() > 900.0
    assert res.requested_limit_requests.min() >= P.min_limit_requests
    assert res.requested_limit_requests.max() <= P.max_limit_requests
