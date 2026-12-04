"""Testes da interface gráfica: simulador em tempo real, requisitos e montagem da tela."""

import signal
from types import SimpleNamespace

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest

from controle_cpu.interface.app import Interface
from controle_cpu.interface.cenarios import CENARIOS, CONTROLADORES
from controle_cpu.interface.requisitos import ATENDE, AVALIANDO, AGUARDANDO, NAO_ATENDE, avaliar
from controle_cpu.interface.simulador import SimuladorTempoReal
from controle_cpu.malha_fechada import simulate_constrained
from controle_cpu.metricas import performance_summary
from controle_cpu.model import ModelParameters, make_time_grid

P = ModelParameters()
T = make_time_grid(P)


def rodar(cenario: str, controlador: str, anti_windup: bool = True) -> SimuladorTempoReal:
    sim = SimuladorTempoReal(CENARIOS[cenario], CONTROLADORES[controlador], anti_windup)
    while not sim.terminou:
        sim.passo()
    return sim


@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("controlador", list(CONTROLADORES))
@pytest.mark.parametrize("anti_windup", [True, False])
def test_tempo_real_igual_a_simulacao_restrita_comum(cenario, controlador, anti_windup):
    c, k = CENARIOS[cenario], CONTROLADORES[controlador]
    sim = rodar(cenario, controlador, anti_windup)
    ref = simulate_constrained(T, k.criar(anti_windup), P,
                               reference_pp=np.full_like(T, c.referencia_pct - 40),
                               disturbance_pp=np.where(T >= c.inicio_perturbacao_s, c.perturbacao_pp, 0.0))
    assert np.allclose(sim.t, T)
    assert np.array_equal(sim.cpu, ref.measured_cpu_percent)
    assert np.array_equal(sim.solicitado, ref.requested_limit_requests)
    assert np.allclose(sim.desejado, 300 + ref.desired_increment_requests)


@pytest.mark.parametrize("controlador", list(CONTROLADORES))
def test_requisitos_do_cenario_nominal_batem_com_a_tabela(controlador):
    sim = rodar("nominal", controlador)
    reqs = avaliar(sim)
    assert [r.status for r in reqs] == [ATENDE] * 5
    resumo = performance_summary(T, sim.cpu - 40, sim.desejado - 300, sim.solicitado - 300, P)
    medidos = [float(r.valor.split()[0].replace(",", ".")) for r in reqs]
    assert medidos[0] == pytest.approx(resumo["tempo_subida_s"], abs=0.01)
    assert medidos[1] == pytest.approx(resumo["tempo_acomodacao_s"], abs=0.01)
    assert medidos[2] == pytest.approx(resumo["sobressinal_pct"], abs=0.01)
    assert medidos[4] == pytest.approx(resumo["recuperacao_perturbacao_s"], abs=0.01)


def test_status_evolui_durante_a_simulacao():
    sim = SimuladorTempoReal(CENARIOS["nominal"], CONTROLADORES["pi"])
    sim.avancar_ate(3.0)
    reqs = avaliar(sim)
    assert reqs[0].status == AVALIANDO and reqs[4].status == AGUARDANDO
    sim.avancar_ate(50.0)
    assert avaliar(sim)[4].status == AVALIANDO   # recuperação só é confirmada ao fim


def test_cenarios_de_saturacao_saturam_e_anti_windup_faz_diferenca():
    com = rodar("saturacao", "pi", True)
    sem = rodar("saturacao", "pi", False)
    assert com.solicitado.max() == 1200 and sem.solicitado.max() == 1200
    assert sem.desejado.max() > com.desejado.max() + 100           # integral acumula sem anti-windup
    assert [r.status for r in avaliar(com)] == [ATENDE] * 5
    assert avaliar(sem)[1].status == NAO_ATENDE                     # acomodação estoura por windup
    queda = rodar("queda", "pi", True)
    assert queda.solicitado.min() == 300
    assert avaliar(queda)[4].status == ATENDE


def test_interface_monta_e_avanca_em_tempo_continuo(tmp_path):
    app = Interface(CENARIOS["nominal"], CONTROLADORES["pid"])
    assert all(a.axes is not None for a in app.dinamicos)          # exigência do blitting
    for _ in range(4):
        app.avancar(0.05)                                          # frações de Ts acumulam
    assert app.sim.ultimo.t == pytest.approx(0.2)
    destino = tmp_path / "quadro.png"
    app.salvar_quadro(60.0, destino)
    assert destino.stat().st_size > 50_000
    assert app.sim.ultimo.t == pytest.approx(60.0)


def test_valores_dos_ganhos_cabem_ao_redimensionar_janela():
    app = Interface(CENARIOS["nominal"], CONTROLADORES["pi"])
    for slider, value in ((app.sl_kp, 39.5), (app.sl_ki, 14.5), (app.sl_kd, 20.5)):
        slider.set_val(value)

    largura = 600
    app.fig.set_size_inches(largura / app.fig.dpi, largura * 9 / 16 / app.fig.dpi)
    app.fig.canvas.draw()
    renderer = app.fig.canvas.get_renderer()
    for slider in (app.sl_kp, app.sl_ki, app.sl_kd):
        valor = slider.valtext.get_window_extent(renderer)
        assert valor.x0 >= slider.ax.bbox.x1
        assert valor.x1 <= app.fig.bbox.x1



def test_ctrl_c_fecha_janela_sem_keyboard_interrupt(monkeypatch):
    app = Interface(CENARIOS["nominal"], CONTROLADORES["pi"])
    sinal_anterior = signal.getsignal(signal.SIGINT)
    fechadas = []

    class Timer:
        def add_callback(self, callback):
            self.callback = callback

        def start(self):
            pass

        def stop(self):
            pass

    timer = Timer()
    fonte = SimpleNamespace(stop=lambda: None)
    monkeypatch.setattr(app.fig.canvas, "new_timer", lambda interval: timer)
    monkeypatch.setattr(app, "_iniciar_animacao", lambda: setattr(app, "_anim", SimpleNamespace(event_source=fonte)))
    monkeypatch.setattr(app.plt, "close", lambda fig: fechadas.append(fig))

    def mostrar():
        signal.raise_signal(signal.SIGINT)
        assert timer.callback() is False

    monkeypatch.setattr(app.plt, "show", mostrar)
    app.executar()

    assert fechadas and all(fig is app.fig for fig in fechadas)
    assert signal.getsignal(signal.SIGINT) is sinal_anterior
