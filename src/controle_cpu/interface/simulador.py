"""Simulação em tempo real, passo a passo, para alimentar a animação.

A cada chamada de :meth:`SimuladorTempoReal.passo`, o controlador discreto
calcula o novo comando a partir da medição atual, o comando é saturado em
[300, 1.200] e arredondado para inteiro, e a planta é integrada exatamente
por um período ``Ts``. É a mesma sequência de
:func:`controle_cpu.malha_fechada.simulate_constrained`; o teste
``tests/test_interface.py`` confere que as duas dão o mesmo resultado.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import expm

from ..model import ModelParameters
from .cenarios import Cenario, Controlador


@dataclass
class Estado:
    """Valores instantâneos exibidos no painel de variáveis."""

    t: float
    cpu_pct: float          # CPU medida = 40 + y + d
    referencia_pct: float
    erro_pp: float          # e = r − z
    perturbacao_pp: float   # d
    limite_desejado: float  # 300 + v, antes da saturação
    limite_solicitado: float  # L_s aplicado (saturado e inteiro)
    limite_efetivo: float   # L_ef = 300 + x
    saturado: str           # "não", "máximo" ou "mínimo"


@dataclass
class SimuladorTempoReal:
    cenario: Cenario
    controlador: Controlador
    anti_windup: bool = True
    ts: float = 0.1
    parametros: ModelParameters = field(default_factory=ModelParameters)

    def __post_init__(self) -> None:
        p = self.parametros
        a = np.array([[-1 / p.admission_time_s, 0, 1 / p.admission_time_s],
                      [p.gain_pp_per_request / p.cpu_time_s, -1 / p.cpu_time_s, 0],
                      [0, 0, 0]], dtype=float)
        m = expm(a * self.ts)
        self._phi, self._gamma = m[:2, :2], m[:2, 2]
        self._low = p.min_limit_requests - p.nominal_limit_requests
        self._high = p.max_limit_requests - p.nominal_limit_requests
        self.passos_totais = round(self.cenario.horizonte_s / self.ts)
        self.reiniciar()

    def reiniciar(self) -> None:
        self._ctrl = self.controlador.criar(self.anti_windup)
        self._ctrl.reset()
        self._x = np.zeros(2)       # [incremento admitido x (req), incremento de CPU y (pp)]
        self.k = 0
        n = self.passos_totais + 1
        self.t = np.full(n, np.nan)
        self.cpu = np.full(n, np.nan)
        self.ref = np.full(n, np.nan)
        self.d = np.full(n, np.nan)
        self.desejado = np.full(n, np.nan)
        self.solicitado = np.full(n, np.nan)
        self.efetivo = np.full(n, np.nan)
        self.ultimo: Estado | None = None

    @property
    def terminou(self) -> bool:
        return self.k > self.passos_totais

    def passo(self) -> Estado:
        """Avança um período Ts e devolve o estado no início do período."""
        if self.terminou:
            return self.ultimo
        p, k = self.parametros, self.k
        t = k * self.ts
        r = self.cenario.referencia_pp(t, p)
        d = self.cenario.perturbacao(t)
        z = self._x[1] + d
        e = r - z
        v = self._ctrl.command(e, z, self.ts)
        sat = min(max(v, self._low), self._high)
        limite = math.floor(p.nominal_limit_requests + sat + 0.5)
        u = limite - p.nominal_limit_requests
        self._ctrl.commit(e, v, sat, self.ts)

        self.t[k], self.cpu[k], self.ref[k], self.d[k] = t, p.nominal_cpu_percent + z, p.nominal_cpu_percent + r, d
        self.desejado[k] = p.nominal_limit_requests + v
        self.solicitado[k] = p.nominal_limit_requests + u
        self.efetivo[k] = p.nominal_limit_requests + self._x[0]
        estado_sat = "máximo" if v > self._high + 1e-9 else "mínimo" if v < self._low - 1e-9 else "não"
        self.ultimo = Estado(t, self.cpu[k], self.ref[k], e, d, self.desejado[k], self.solicitado[k],
                             self.efetivo[k], estado_sat)
        self._x = self._phi @ self._x + self._gamma * u
        self.k += 1
        return self.ultimo

    def avancar_ate(self, t_alvo: float) -> Estado | None:
        while not self.terminou and self.k * self.ts <= t_alvo + 1e-9:
            self.passo()
        return self.ultimo
