import json
import math

import numpy as np
import pytest

from controle_cpu import ModelParameters, make_time_grid
from controle_cpu.comparacao import build_table, salvar_resultado
from controle_cpu.malha_fechada import simulate_linear
from controle_cpu.metricas import performance_summary, stability_margins, step_metrics


def test_step_metrics_match_second_order_formulas():
    zeta, wn = 0.5, 1.0
    t = np.linspace(0, 30, 300_001)
    wd = wn * math.sqrt(1 - zeta**2)
    y = 1 - np.exp(-zeta * wn * t) * (np.cos(wd * t) + zeta / math.sqrt(1 - zeta**2) * np.sin(wd * t))
    m = step_metrics(t, y, reference=1.0, final_value=1.0)
    assert m.overshoot_pct == pytest.approx(100 * math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2)), rel=1e-4)
    assert m.rise_time_s == pytest.approx(1.6390, abs=2e-3)  # valor tabelado para ζ = 0,5
    assert m.steady_state_error_pp == pytest.approx(0.0)


def test_margins_match_known_systems():
    m = stability_margins([1.0], [1.0, 1.0, 0.0])  # 1/[s(s+1)]
    assert m.phase_margin_deg == pytest.approx(51.83, abs=0.01)
    assert math.isinf(m.gain_margin)
    m = stability_margins([4.0], [1.0, 3.0, 3.0, 1.0])  # 4/(s+1)³, Kcrít = 8
    assert m.gain_margin == pytest.approx(2.0, rel=1e-6)
    assert m.phase_crossover_rad_s == pytest.approx(math.sqrt(3), rel=1e-6)


def test_table_handles_pending_unstable_and_proportional_results(tmp_path):
    p = ModelParameters()
    t = make_time_grid(p)
    res = simulate_linear(t, [10.0], [1.0], p)  # P ilustrativo: erro estacionário
    final = 25 * 0.4 / 1.4
    s = performance_summary(t, res.measured_cpu_increment_pp, res.desired_increment_requests,
                            res.requested_increment_requests, p, final)
    assert s["erro_regime_pp"] == pytest.approx(25 / 1.4)
    assert math.isnan(s["recuperacao_perturbacao_s"])
    salvar_resultado(tmp_path / "p.json", "P", "K = 10", True, [-0.4 + 0.3j, -0.4 - 0.3j], None, s, None)
    unstable = {k: math.nan for k in s}
    salvar_resultado(tmp_path / "pd.json", "PD", "instável", False, [0.1 + 1j, 0.1 - 1j], None, unstable)
    assert json.loads((tmp_path / "pd.json").read_text())["linear"]["tempo_subida_s"] is None
    table = build_table(tmp_path)
    assert "pendente (Integrante 3)" in table and "pendente (Integrante 5)" in table
    assert "não retorna" in table
    assert "N/A" in table
