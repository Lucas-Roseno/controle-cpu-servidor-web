"""Planta em duas etapas e simulação exata para entrada constante por intervalo.

O comando u é o incremento SOLICITADO. O estado x é o incremento EFETIVO
após a dinâmica de admissão. A perturbação é aditiva na saída medida.
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.linalg import expm


@dataclass(frozen=True)
class ModelParameters:
    nominal_limit_requests: float = 300.0
    nominal_cpu_percent: float = 40.0
    admission_time_s: float = 2.0
    cpu_time_s: float = 3.0
    gain_pp_per_request: float = 0.04
    min_limit_requests: float = 300.0
    max_limit_requests: float = 1200.0
    target_cpu_percent: float = 65.0
    disturbance_start_s: float = 45.0
    disturbance_pp: float = 8.0
    horizon_s: float = 90.0

    def __post_init__(self) -> None:
        values = np.array(list(vars(self).values()), dtype=float)
        if not np.all(np.isfinite(values)):
            raise ValueError("Todos os parâmetros devem ser finitos.")
        if self.admission_time_s <= 0 or self.cpu_time_s <= 0 or self.gain_pp_per_request <= 0:
            raise ValueError("Constantes de tempo e ganho devem ser positivos.")
        if not self.min_limit_requests <= self.nominal_limit_requests <= self.max_limit_requests:
            raise ValueError("O limite nominal deve estar na faixa permitida.")
        if self.horizon_s <= 0 or not 0 <= self.disturbance_start_s <= self.horizon_s:
            raise ValueError("Horizonte ou instante da perturbação inválido.")

    @property
    def reference_increment_pp(self) -> float:
        return self.target_cpu_percent - self.nominal_cpu_percent

    @property
    def equilibrium_command_requests(self) -> float:
        """Comando estacionário ideal sem perturbação, antes de restrições."""
        return self.reference_increment_pp / self.gain_pp_per_request

    @property
    def numerator(self) -> NDArray[np.float64]:
        return np.array([self.gain_pp_per_request], dtype=float)

    @property
    def denominator(self) -> NDArray[np.float64]:
        return np.array(
            [self.admission_time_s * self.cpu_time_s,
             self.admission_time_s + self.cpu_time_s, 1.0],
            dtype=float,
        )


@dataclass(frozen=True)
class SimulationResult:
    time_s: NDArray[np.float64]
    requested_increment_requests: NDArray[np.float64]
    admitted_increment_requests: NDArray[np.float64]
    plant_cpu_increment_pp: NDArray[np.float64]
    disturbance_pp: NDArray[np.float64]
    measured_cpu_increment_pp: NDArray[np.float64]
    measured_cpu_percent: NDArray[np.float64]
    requested_limit_requests: NDArray[np.float64]
    reference_cpu_percent: NDArray[np.float64]


def make_time_grid(parameters: ModelParameters, sample_s: float = 0.1) -> NDArray[np.float64]:
    """Cria amostras uniformes, incluindo 0, t=45 s e o instante final.

    Exige que o horizonte seja múltiplo inteiro de sample_s. Para representar
    exatamente o salto da perturbação, exige também essa propriedade em t_d.
    """
    if not np.isfinite(sample_s) or sample_s <= 0:
        raise ValueError("O período de amostragem deve ser positivo e finito.")
    count = round(parameters.horizon_s / sample_s)
    event_index = round(parameters.disturbance_start_s / sample_s)
    if (not np.isclose(count * sample_s, parameters.horizon_s, atol=1e-9)
            or not np.isclose(event_index * sample_s, parameters.disturbance_start_s, atol=1e-9)):
        raise ValueError("A grade deve incluir o instante final e a perturbação.")
    return np.linspace(0.0, parameters.horizon_s, count + 1)


def step_signal(time_s: ArrayLike, amplitude: float, onset_s: float = 0.0) -> NDArray[np.float64]:
    time = np.asarray(time_s, dtype=float)
    if time.ndim != 1 or not np.all(np.isfinite(time)) or not np.isfinite(amplitude) or not np.isfinite(onset_s):
        raise ValueError("Tempo, amplitude e início devem ser finitos.")
    return np.where(time >= onset_s, float(amplitude), 0.0)


def simulate_open_loop(
    time_s: ArrayLike,
    command_increment_requests: ArrayLike,
    disturbance_pp: ArrayLike | None = None,
    parameters: ModelParameters | None = None,
) -> SimulationResult:
    """Simula a planta linear com u constante em [t_k, t_{k+1}).

    Sem saturação ou arredondamento: esses efeitos cabem aos experimentos de
    controle. Para avaliar um comando limitado, aplique a limitação antes da
    chamada. d[k] é somado apenas à saída amostrada e não muda o estado.
    """
    p = parameters or ModelParameters()
    time = np.asarray(time_s, dtype=float)
    command = np.asarray(command_increment_requests, dtype=float)
    disturbance = np.zeros_like(time) if disturbance_pp is None else np.asarray(disturbance_pp, dtype=float)
    if (time.ndim != 1 or time.size < 2 or not np.isclose(time[0], 0.0)
            or not np.all(np.diff(time) > 0)):
        raise ValueError("O tempo deve começar em zero e ser estritamente crescente.")
    if command.shape != time.shape or disturbance.shape != time.shape:
        raise ValueError("Comando e perturbação devem ter o mesmo tamanho do tempo.")
    if not all(np.all(np.isfinite(x)) for x in (time, command, disturbance)):
        raise ValueError("As séries não podem conter valores não finitos.")

    # Sistema aumentado: expm fornece a transição exata sob retenção de ordem zero.
    augmented = np.array([
        [-1 / p.admission_time_s, 0, 1 / p.admission_time_s],
        [p.gain_pp_per_request / p.cpu_time_s, -1 / p.cpu_time_s, 0],
        [0, 0, 0],
    ], dtype=float)
    states = np.zeros((time.size, 2), dtype=float)
    transitions: dict[float, NDArray[np.float64]] = {}
    for k, dt in enumerate(np.diff(time)):
        key = round(float(dt), 12)
        if key not in transitions:
            transitions[key] = expm(augmented * dt)
        matrix = transitions[key]
        states[k + 1] = matrix[:2, :2] @ states[k] + matrix[:2, 2] * command[k]

    measured = states[:, 1] + disturbance
    return SimulationResult(
        time_s=time,
        requested_increment_requests=command,
        admitted_increment_requests=states[:, 0],
        plant_cpu_increment_pp=states[:, 1],
        disturbance_pp=disturbance,
        measured_cpu_increment_pp=measured,
        measured_cpu_percent=p.nominal_cpu_percent + measured,
        requested_limit_requests=p.nominal_limit_requests + command,
        reference_cpu_percent=np.full_like(time, p.target_cpu_percent),
    )
