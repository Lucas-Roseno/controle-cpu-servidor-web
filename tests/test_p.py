import math

import numpy as np
import pytest

from controle_cpu import ModelParameters, make_time_grid
from controle_cpu.controllers.p import (
    ADOPTED_GAINS,
    DiscreteP,
    PGains,
    characteristic_polynomial,
    closed_loop_poles,
    damping_ratio,
    dc_gain,
    is_stable,
    kp_critical_damping,
    kp_for_overshoot,
    kp_for_steady_state_error,
    max_kp_without_initial_saturation,
    natural_frequency,
    routh_first_column,
    steady_state_error_pp,
)
from controle_cpu.malha_fechada import loop_polynomials, simulate_constrained, simulate_linear
from controle_cpu.metricas import performance_summary, stability_margins

P = ModelParameters()
T = make_time_grid(P)


def linear_summary(g: PGains) -> dict:
    res = simulate_linear(T, g.numerator, g.denominator, P)
    final = P.reference_increment_pp * dc_gain(g, P)
    return performance_summary(T, res.measured_cpu_increment_pp, res.desired_increment_requests,
                               res.requested_increment_requests, P, final)


def test_adopted_structure_and_transfer_function():
    g = ADOPTED_GAINS
    assert g.kp == 20.0
    assert np.allclose(g.numerator, [20.0]) and np.allclose(g.denominator, [1.0])
    assert np.allclose(characteristic_polynomial(g), [6.0, 5.0, 1.8])


def test_pole_sum_matches_coefficient_of_s():
    """P não altera o coeficiente de s¹: soma dos polos é sempre −5/6 (duas raízes)."""
    for kp in (0.5, 1.0417, 5.0, 20.0, 100.0, 600.0):
        poles = closed_loop_poles(PGains(kp))
        assert poles.sum().real == pytest.approx(-5 / 6, rel=1e-10)


def test_critical_damping_limit_marks_double_pole():
    kp_crit = kp_critical_damping()
    assert kp_crit == pytest.approx(1 / 0.96)
    poles = closed_loop_poles(PGains(kp_crit))
    # discriminante zero ⇒ polo duplo real em −5/12
    assert np.max(np.abs(poles.imag)) < 1e-8
    assert np.allclose(poles.real, -5 / 12)
    # logo abaixo: dois reais distintos; logo acima: par complexo com parte real −5/12
    assert np.all(np.abs(closed_loop_poles(PGains(0.99 * kp_crit)).imag) < 1e-8)
    hot = closed_loop_poles(PGains(1.5 * kp_crit))
    assert np.all(np.abs(hot.imag) > 1e-8) and np.allclose(hot.real, -5 / 12)


def test_damping_ratio_and_natural_frequency_relations():
    # ωₙ² = (1 + k·Kp)/a₂ e ζ = a₁/(2·a₂·ωₙ)
    for kp in (1.5, 20.0, 100.0):
        wn = natural_frequency(kp)
        zeta = damping_ratio(kp)
        assert wn**2 == pytest.approx((1 + 0.04 * kp) / 6)
        assert zeta == pytest.approx(5 / (2 * 6 * wn))
        # pares: polos de MF em −ζωₙ ± j·ωₙ√(1−ζ²)
        poles = closed_loop_poles(PGains(kp))
        pair = poles[np.abs(poles.imag) > 1e-9]
        if pair.size:
            assert pair[0].real == pytest.approx(-zeta * wn)
            assert abs(pair[0]) == pytest.approx(wn)


def test_overshoot_and_error_bounds_from_closed_form():
    kp_mp = kp_for_overshoot(10.0)
    assert damping_ratio(kp_mp) == pytest.approx(0.591155, abs=1e-5)
    # bate com a simulação no limite exato
    s = linear_summary(PGains(kp_mp))
    assert s["sobressinal_pct"] == pytest.approx(10.0, abs=0.05)
    assert kp_for_steady_state_error(1.0) == pytest.approx(600.0)
    assert steady_state_error_pp(600.0) == pytest.approx(1.0)
    assert max_kp_without_initial_saturation() == pytest.approx(36.0)


def test_requirements_c_and_d_are_disjoint():
    """Lema 1 e Lema 2 do item 24 têm faixas disjuntas em Kp."""
    assert kp_for_overshoot(10.0) < kp_for_steady_state_error(1.0)
    with pytest.raises(ValueError):
        kp_for_overshoot(0.0)
    with pytest.raises(ValueError):
        kp_for_steady_state_error(-1.0)


def test_routh_and_stability_hold_for_any_positive_kp():
    # 2ª ordem com todos os coeficientes positivos é estável; só vale Kp > −25
    for kp in (0.1, 1.0, 20.0, 50.0, 600.0):
        assert np.all(routh_first_column(PGains(kp)) > 0)
        assert is_stable(PGains(kp))
    with pytest.raises(ValueError):
        PGains(kp=-1.0)
    with pytest.raises(ValueError):
        PGains(kp=0.0)


def test_adopted_p_satisfies_all_requirements_except_steady_state_error():
    s = linear_summary(ADOPTED_GAINS)
    assert s["tempo_subida_s"] <= 8
    assert s["tempo_acomodacao_s"] <= 18
    assert s["sobressinal_pct"] <= 10
    assert abs(s["erro_regime_pp"]) > 1            # requisito d NÃO é atendido
    assert s["erro_regime_pp"] == pytest.approx(25 / 1.8, rel=1e-6)
    assert 300 <= s["limite_solicitado_min_req"] and s["limite_solicitado_max_req"] <= 1200
    assert not s["saturou"]
    assert math.isnan(s["recuperacao_perturbacao_s"])  # CPU nunca volta a 65 ± 0,5%


def test_margins_are_infinite_because_dc_loop_gain_stays_below_one():
    g = ADOPTED_GAINS
    poly = loop_polynomials(g.numerator, g.denominator, P)
    m = stability_margins(poly["L_num"], poly["L_den"])
    assert math.isinf(m.gain_margin) and math.isinf(m.phase_margin_deg)
    w = np.logspace(-4, 3, 2000)
    magnitude = np.abs(np.polyval(poly["L_num"], 1j * w) / np.polyval(poly["L_den"], 1j * w))
    # |L(0)| = k·Kp = 0,8; |L(jω)| é decrescente em ω para este par de polos reais
    assert magnitude.max() == pytest.approx(0.04 * g.kp, rel=1e-3) and magnitude.max() < 1


def test_command_time_history_follows_initial_and_final_value_theorems():
    g = ADOPTED_GAINS
    res = simulate_linear(T, g.numerator, g.denominator, P)
    k45 = int(round(45 / 0.1))
    # u(0⁺) = Kp·r (por teorema do valor inicial em sU)
    assert res.requested_increment_requests[0] == pytest.approx(25 * g.kp)
    # regime antes de 45 s: Kp·r·S(0) = Kp·r/(1 + k·Kp)
    pre = res.requested_increment_requests[k45 - 1]
    assert pre == pytest.approx(25 * g.kp / (1 + 0.04 * g.kp), abs=1e-3)
    # salto em 45 s: cai Kp·d (erro cai 8 pp)
    assert res.requested_increment_requests[k45] == pytest.approx(pre - 8 * g.kp, abs=1e-3)


def test_discrete_p_is_memoryless_and_matches_kp_times_error():
    g = ADOPTED_GAINS
    pc = DiscreteP(g)
    assert pc.command(10.0, 0.0, 0.1) == pytest.approx(200.0)
    assert pc.command(-5.0, 0.0, 0.1) == pytest.approx(-100.0)
    pc.commit(10.0, 200.0, 200.0, 0.1)  # sem estado: valor subsequente idêntico
    assert pc.command(10.0, 0.0, 0.1) == pytest.approx(200.0)
    pc.reset()
    assert pc.command(10.0, 0.0, 0.1) == pytest.approx(200.0)


def test_constrained_simulation_without_active_limits_tracks_linear():
    g = ADOPTED_GAINS
    lin = simulate_linear(T, g.numerator, g.denominator, P)
    con = simulate_constrained(T, DiscreteP(g), P, saturate=True, integer_limit=True)
    assert np.max(np.abs(con.measured_cpu_percent - lin.measured_cpu_percent)) < 0.1
    assert np.allclose(con.requested_limit_requests, np.round(con.requested_limit_requests))
    assert con.requested_limit_requests.min() >= 300 and con.requested_limit_requests.max() <= 1200
    # arredondar para inteiro muda a CPU em no máximo ~0,02 pp (0,5 req · 0,04 pp/req)
    real = simulate_constrained(T, DiscreteP(g), P, saturate=True, integer_limit=False)
    assert np.max(np.abs(con.measured_cpu_percent - real.measured_cpu_percent)) < 0.03


def test_update_period_keeps_requirements_up_to_two_seconds():
    g = ADOPTED_GAINS
    overshoot = []
    for ts in (0.1, 0.5, 1.0, 2.0):
        res = simulate_constrained(T, DiscreteP(g), P, saturate=False, integer_limit=False,
                                   update_period_s=ts)
        s = performance_summary(T, res.measured_cpu_increment_pp, res.desired_increment_requests,
                                res.requested_increment_requests, P)
        overshoot.append(s["sobressinal_pct"])
        # requisitos a, b, c continuam cumpridos para qualquer Ts ≤ 2 s
        assert s["tempo_subida_s"] <= 8 and s["tempo_acomodacao_s"] <= 18 and s["sobressinal_pct"] <= 10
    assert overshoot == sorted(overshoot)   # degrada monotonicamente


def test_large_kp_saturates_and_moves_steady_state_toward_reference():
    g = PGains(kp=600.0)
    con = simulate_constrained(T, DiscreteP(g), P)
    s = performance_summary(T, con.measured_cpu_increment_pp, con.desired_increment_requests,
                            con.requested_increment_requests, P)
    assert s["saturou"]
    assert con.requested_limit_requests.max() <= 1200 and con.requested_limit_requests.min() >= 300
    # mesmo saturado, Kp alto reduz o erro de regime bem abaixo do Kp = 20
    assert abs(s["erro_antes_perturbacao_pp"]) < abs(linear_summary(ADOPTED_GAINS)["erro_antes_perturbacao_pp"])


def test_simular_adotado_exposes_contract_for_graficos_comparativos():
    from controle_cpu.controllers.p import simular_adotado

    lin, con = simular_adotado(T, P)
    assert lin.time_s is T
    assert con.measured_cpu_percent.shape == T.shape
    assert con.requested_limit_requests.min() >= 300 and con.requested_limit_requests.max() <= 1200
