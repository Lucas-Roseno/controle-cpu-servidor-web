"""Avaliação dos requisitos durante a simulação (retângulo de requisitos).

Usa as mesmas convenções de ``controle_cpu.metricas``: subida de 10% a 90% e
acomodação na faixa de 2% em [0, 45) s; erro em regime ao fim dessa janela;
recuperação como o tempo, após 45 s, até a CPU voltar em definitivo à faixa
de ±2% da variação de referência (±0,5 pp no cenário nominal).

Como a interface só usa controladores com ação integral (PI e PID), o valor
final esperado é a própria referência. Enquanto a decisão depende de amostras
futuras, o status fica "em avaliação"; um requisito é reprovado assim que a
violação se torna inevitável.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..metricas import SETTLING_FRACTION, _first_crossing, disturbance_metrics, step_metrics
from .simulador import SimuladorTempoReal

AGUARDANDO, AVALIANDO, ATENDE, NAO_ATENDE = "aguardando", "em avaliação", "ATENDE", "NÃO ATENDE"

METAS = {"subida": 8.0, "acomodacao": 18.0, "sobressinal": 10.0, "erro": 1.0, "recuperacao": 18.0}


@dataclass(frozen=True)
class Requisito:
    nome: str
    meta: str
    valor: str
    status: str


def _fmt(x: float, nd: int = 2, unidade: str = "s") -> str:
    if abs(x) < 0.5 * 10**-nd:
        x = 0.0
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−") + f" {unidade}"


def _ultima_saida(t: np.ndarray, desvio: np.ndarray, faixa: float) -> float | None:
    """Instante em que o sinal entrou em definitivo na faixa; None se está fora agora."""
    fora = np.abs(desvio) > faixa
    if fora.size == 0 or fora[-1]:
        return None
    idx = np.nonzero(fora)[0]
    return float(t[0]) if idx.size == 0 else float(t[idx[-1] + 1])


def avaliar(sim: SimuladorTempoReal) -> list[Requisito]:
    n = sim.k
    t_atual = (n - 1) * sim.ts if n else 0.0
    fim = sim.terminou
    t, cpu = sim.t[:n], sim.cpu[:n]
    td = sim.cenario.inicio_perturbacao_s
    r = sim.cenario.referencia_pct - sim.parametros.nominal_cpu_percent
    faixa = SETTLING_FRACTION * abs(r)
    antes = t < td
    ta, ya = t[antes], cpu[antes] - sim.parametros.nominal_cpu_percent
    janela_fechada = t_atual >= td
    out: list[Requisito] = []
    # Com a janela [0, 45) fechada, os valores definitivos vêm de metricas.step_metrics, com o
    # valor final igual à última amostra antes de 45 s: a mesma convenção da tabela do item 25.
    final = step_metrics(ta, ya, r) if janela_fechada and ta.size else None

    # Tempo de subida (10–90%).
    t10 = _first_crossing(ta, ya, 0.1 * r) if ta.size else math.nan
    t90 = _first_crossing(ta, ya, 0.9 * r) if ta.size else math.nan
    meta = METAS["subida"]
    if final is not None and math.isfinite(final.rise_time_s):
        tr = final.rise_time_s
        out.append(Requisito("Tempo de subida (10–90%)", f"≤ {meta:.0f} s", _fmt(tr), ATENDE if tr <= meta else NAO_ATENDE))
    elif math.isfinite(t90):
        tr = t90 - t10
        out.append(Requisito("Tempo de subida (10–90%)", f"≤ {meta:.0f} s", _fmt(tr), ATENDE if tr <= meta else NAO_ATENDE))
    elif janela_fechada or (math.isfinite(t10) and t_atual - t10 > meta):
        out.append(Requisito("Tempo de subida (10–90%)", f"≤ {meta:.0f} s", f"> {meta:.0f} s", NAO_ATENDE))
    else:
        out.append(Requisito("Tempo de subida (10–90%)", f"≤ {meta:.0f} s", "—", AVALIANDO))

    # Tempo de acomodação (2%).
    meta = METAS["acomodacao"]
    entrada = _ultima_saida(ta, ya - r, faixa) if ta.size else None
    if final is not None:
        entrada = None if math.isnan(final.settling_time_s) else final.settling_time_s
        if entrada is None:
            out.append(Requisito("Tempo de acomodação (2%)", f"≤ {meta:.0f} s", "fora da faixa", NAO_ATENDE))
        else:
            out.append(Requisito("Tempo de acomodação (2%)", f"≤ {meta:.0f} s", _fmt(entrada),
                                 ATENDE if entrada <= meta else NAO_ATENDE))
    elif entrada is None:
        status = NAO_ATENDE if t_atual > meta else AVALIANDO
        out.append(Requisito("Tempo de acomodação (2%)", f"≤ {meta:.0f} s", "fora" if status == AVALIANDO else f"> {meta:.0f} s", status))
    else:
        status = NAO_ATENDE if entrada > meta else AVALIANDO
        out.append(Requisito("Tempo de acomodação (2%)", f"≤ {meta:.0f} s", _fmt(entrada), status))

    # Sobressinal máximo.
    meta = METAS["sobressinal"]
    mp = final.overshoot_pct if final is not None else max(0.0, (float(ya.max()) - r) / r * 100.0) if ya.size else 0.0
    status = NAO_ATENDE if mp > meta else ATENDE if janela_fechada else AVALIANDO
    out.append(Requisito("Sobressinal máximo", f"≤ {meta:.0f} %", _fmt(mp, 2, "%"), status))

    # Erro em regime permanente (fim da janela antes da perturbação).
    meta = METAS["erro"]
    erro = final.steady_state_error_pp if final is not None else r - float(ya[-1]) if ya.size else r
    status = (ATENDE if abs(erro) <= meta else NAO_ATENDE) if janela_fechada else AVALIANDO
    out.append(Requisito("Erro em regime permanente", f"≤ {meta:.0f} pp", _fmt(abs(erro), 2, "pp"), status))

    # Recuperação da perturbação.
    meta = METAS["recuperacao"]
    if not janela_fechada:
        out.append(Requisito("Recuperação da perturbação", f"≤ {meta:.0f} s", "—", AGUARDANDO))
    else:
        depois = t >= td
        entrada = _ultima_saida(t[depois], cpu[depois] - sim.cenario.referencia_pct, faixa)
        if fim:
            rec = disturbance_metrics(t, cpu - sim.parametros.nominal_cpu_percent, r, td).recovery_time_s
            entrada = None if math.isnan(rec) else td + rec
        if entrada is None:
            status = NAO_ATENDE if (t_atual - td > meta or fim) else AVALIANDO
            valor = "não voltou" if fim else "fora" if status == AVALIANDO else f"> {meta:.0f} s"
            out.append(Requisito("Recuperação da perturbação", f"≤ {meta:.0f} s", valor, status))
        else:
            rec = entrada - td
            status = NAO_ATENDE if rec > meta else ATENDE if fim else AVALIANDO
            out.append(Requisito("Recuperação da perturbação", f"≤ {meta:.0f} s",
                                 _fmt(rec), status))
    return out
