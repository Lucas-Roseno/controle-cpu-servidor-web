"""Cenários e controladores disponíveis na interface gráfica.

Cada cenário define a referência e a perturbação (ambas em pp, relativas ao
ponto nominal de 40% de CPU) como funções do tempo. Os controladores são os
adotados no trabalho teórico, sem nenhum ganho novo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ..controllers.pi import ADOPTED_GAINS as PI_GAINS
from ..controllers.pi import DiscretePI
from ..controllers.pid import ADOPTED_GAINS as PID_GAINS
from ..controllers.pid import DiscretePID
from ..model import ModelParameters


@dataclass(frozen=True)
class Cenario:
    nome: str
    titulo: str
    descricao: str
    referencia_pct: float          # CPU desejada, em %
    perturbacao_pp: float          # degrau aditivo na saída, em pp
    inicio_perturbacao_s: float = 45.0
    horizonte_s: float = 90.0

    def referencia_pp(self, t: float, p: ModelParameters) -> float:
        return self.referencia_pct - p.nominal_cpu_percent

    def perturbacao(self, t: float) -> float:
        return self.perturbacao_pp if t >= self.inicio_perturbacao_s else 0.0


CENARIOS: dict[str, Cenario] = {
    "nominal": Cenario(
        "nominal", "Cenário nominal do enunciado",
        "Referência 40% → 65% em t = 0 e carga extra de +8 pp a partir de t = 45 s.",
        65.0, 8.0),
    "saturacao": Cenario(
        "saturacao", "Demonstração da saturação",
        "Referência 40% → 74% (exige L_s = 1.150 em regime) e carga extra de +8 pp em t = 45 s: "
        "o transitório pede mais de 1.200 requisições e o limite satura.",
        74.0, 8.0),
    "queda": Cenario(
        "queda", "Saturação no limite inferior",
        "Referência 40% → 65% e carga extra de +24 pp em t = 45 s: o controlador tenta reduzir o "
        "limite abaixo de 300 requisições e satura no mínimo.",
        65.0, 24.0),
}


@dataclass(frozen=True)
class Controlador:
    nome: str
    kp: float
    ki: float
    kd: float
    tf: float | None
    fabrica: Callable[[bool], object]   # recebe anti_windup e devolve o controlador discreto

    def criar(self, anti_windup: bool = True):
        return self.fabrica(anti_windup)


CONTROLADORES: dict[str, Controlador] = {
    "pi": Controlador("PI", PI_GAINS.kp, PI_GAINS.ki, 0.0, None,
                      lambda aw: DiscretePI(PI_GAINS, "condicional" if aw else "nenhum")),
    "pid": Controlador("PID", PID_GAINS.kp, PID_GAINS.ki, PID_GAINS.kd, PID_GAINS.tf,
                       lambda aw: DiscretePID(PID_GAINS, "conditional" if aw else "none")),
}
