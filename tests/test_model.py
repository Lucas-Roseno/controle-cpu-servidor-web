import numpy as np
import pytest

from controle_cpu import ModelParameters, make_time_grid, simulate_open_loop, step_signal


def test_transfer_function_and_step_response_match_analytic_model():
    p = ModelParameters()
    assert np.allclose(p.denominator, [6, 5, 1])
    assert np.allclose(np.sort(np.roots(p.denominator)), [-0.5, -1 / 3])
    t = make_time_grid(p)
    u = step_signal(t, 625)
    result = simulate_open_loop(t, u, parameters=p)
    analytic = 0.04 * 625 * (1 + 2 * np.exp(-t / 2) - 3 * np.exp(-t / 3))
    assert np.allclose(result.plant_cpu_increment_pp, analytic, atol=1e-9)
    assert result.measured_cpu_percent[-1] == pytest.approx(65, abs=1e-8)
    assert result.requested_limit_requests[-1] == pytest.approx(925)


def test_output_disturbance_changes_measurement_not_plant_state():
    p = ModelParameters()
    t = make_time_grid(p)
    u = step_signal(t, 625)
    d = step_signal(t, 8, 45)
    baseline = simulate_open_loop(t, u, parameters=p)
    disturbed = simulate_open_loop(t, u, d, p)
    k = np.searchsorted(t, 45)
    assert np.allclose(disturbed.plant_cpu_increment_pp, baseline.plant_cpu_increment_pp)
    assert disturbed.measured_cpu_percent[k] - baseline.measured_cpu_percent[k] == pytest.approx(8)
    assert disturbed.measured_cpu_percent[-1] == pytest.approx(73, abs=1e-8)


def test_input_contract_rejects_invalid_series():
    p = ModelParameters()
    t = make_time_grid(p)
    with pytest.raises(ValueError):
        simulate_open_loop(t, np.zeros(t.size - 1), parameters=p)
