"""Tabela comparativa do item 25 a partir de ``resultados/<controlador>.json``.

Cada integrante exporta um JSON com ``salvar_resultado`` (ou no mesmo formato
de ``resultados/pi.json``) e executa, na raiz do repositório:

    .venv/bin/python -m controle_cpu.comparacao

O comando reescreve ``docs/tabela_comparativa.md``. Controladores sem arquivo
aparecem como pendentes; configurações instáveis aparecem com "N/A" nas
métricas que não se aplicam.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from .metricas import Margins

ORDER = ("P", "PI", "PD", "PID")
RESPONSAVEIS = {"P": "Integrante 2", "PI": "Integrante 3", "PD": "Integrante 4", "PID": "Integrante 5"}
REQUISITOS = "tr ≤ 8 s · ts ≤ 18 s · Mp ≤ 10% · erro ≤ 1 pp · MF ≥ 45° (preferencial) · 300 ≤ L_s ≤ 1.200"


def _json_number(value: Any) -> Any:
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, float) and math.isinf(value):
        return "inf"
    return value


def salvar_resultado(
    path: Path,
    controlador: str,
    ganhos_texto: str,
    estavel: bool,
    polos: list[complex],
    margens: Margins | None,
    linear: dict[str, Any],
    restrito: dict[str, Any] | None = None,
    restrito_descricao: str = "",
    extras: dict[str, Any] | None = None,
) -> None:
    """Grava o JSON lido por esta tabela.

    ``linear`` e ``restrito`` devem vir de ``metricas.performance_summary``.
    Para sistemas instáveis, passe ``margens=None`` e as métricas que não
    se aplicam como ``math.nan``.
    """
    payload: dict[str, Any] = {
        "controlador": controlador,
        "responsavel": RESPONSAVEIS.get(controlador, ""),
        "ganhos_texto": ganhos_texto,
        "estavel": bool(estavel),
        "polos_malha_fechada": [[float(z.real), float(z.imag)] for z in polos],
        "margens": None if margens is None else {
            "ganho_db": _json_number(margens.gain_margin_db),
            "fase_graus": _json_number(margens.phase_margin_deg),
            "w_cruzamento_ganho_rad_s": _json_number(margens.gain_crossover_rad_s),
            "w_cruzamento_fase_rad_s": _json_number(margens.phase_crossover_rad_s),
        },
        "linear": {k: _json_number(v) for k, v in linear.items()},
        "restrito": None if restrito is None else {k: _json_number(v) for k, v in restrito.items()},
        "restrito_descricao": restrito_descricao,
    }
    payload.update(extras or {})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _num(value: Any, nd: int = 2, stable: bool = True) -> str:
    if not stable or value is None:
        return "N/A"
    if value == "inf" or (isinstance(value, float) and math.isinf(value)):
        return "∞"
    if isinstance(value, bool):
        return "sim" if value else "não"
    number = float(value)
    if abs(number) < 0.5 * 10**-nd:
        number = 0.0
    return f"{number:.{nd}f}".replace(".", ",").replace("-", "−")


def _poles(data: dict) -> str:
    out = []
    for re, im in data.get("polos_malha_fechada", []):
        if im > 1e-9:
            out.append(f"{_num(re, 3)} ± j{_num(im, 3)}")
        elif abs(im) <= 1e-9:
            out.append(_num(re, 3))
    return "; ".join(out) or "—"


def _meets(m: dict, pm: Any, key_max: str, key_min: str) -> bool:
    def ok(value: Any, limit: float) -> bool:
        return value is not None and value != "inf" and float(value) <= limit

    pm_ok = pm == "inf" or (pm is not None and float(pm) >= 45.0)
    return (ok(m.get("tempo_subida_s"), 8.0) and ok(m.get("tempo_acomodacao_s"), 18.0)
            and ok(m.get("sobressinal_pct"), 10.0) and m.get("erro_regime_pp") is not None
            and abs(float(m["erro_regime_pp"])) <= 1.0 and pm_ok
            and float(m[key_max]) <= 1200 + 1e-9 and float(m[key_min]) >= 300 - 1e-9)


def _row(name: str, data: dict | None, scenario: str) -> list[str]:
    if data is None or data.get(scenario) is None:
        status = "pendente" if data is None else "não informado"
        return [f"**{name}**", f"{status} ({RESPONSAVEIS.get(name, '')})"] + ["—"] * 12
    m, st = data[scenario], bool(data["estavel"])
    margins = data.get("margens") or {}
    gm, pm = margins.get("ganho_db"), margins.get("fase_graus")
    key = "solicitado" if scenario == "linear" else "aplicado"
    kmax, kmin = f"limite_{key}_max_req", f"limite_{key}_min_req"
    return [
        f"**{name}**", data["ganhos_texto"], "sim" if st else "**não**",
        _num(m.get("tempo_subida_s"), 2, st), _num(m.get("tempo_acomodacao_s"), 2, st),
        _num(m.get("sobressinal_pct"), 2, st), _num(m.get("erro_regime_pp"), 3, st),
        _num(gm, 1, st) + (" dB" if st and gm not in (None, "inf") else ""),
        ("indefinida" if st and pm == "inf" else _num(pm, 1, st) + ("°" if st and pm is not None else "")),
        _num(m.get(kmax), 0, st), _num(m.get("pico_perturbacao_pp"), 2, st),
        _num(m.get("recuperacao_perturbacao_s"), 2, st) if st and m.get("recuperacao_perturbacao_s") is not None
        else ("não retorna" if st else "N/A"),
        _num(m.get("erro_final_pp"), 3, st),
        ("sim" if _meets(m, pm, kmax, kmin) else "**não**") if st else "**não**",
    ]


HEADER = ["Controlador", "Ganhos", "Estável?", "tr (s)", "ts (s)", "Mp (%)", "Erro regime (pp)",
          "MG", "MF", "L_s máx (req.)", "Pico após 45 s (pp)", "Recuperação (s)", "Erro em 90 s (pp)",
          "Atende a–f?"]


def _table(rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(HEADER) + " |", "|" + "|".join("---" for _ in HEADER) + "|"]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


def build_table(results_dir: Path) -> str:
    data = {}
    for name in ORDER:
        path = results_dir / f"{name.lower()}.json"
        data[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    linear = _table([_row(n, data[n], "linear") for n in ORDER])
    restricted = _table([_row(n, data[n], "restrito") for n in ORDER])
    notes = [f"- **{n}**: {data[n]['restrito_descricao']}" for n in ORDER
             if data[n] and data[n].get("restrito_descricao")]
    poles = [f"- **{n}**: {_poles(data[n])} s⁻¹" for n in ORDER if data[n]]
    return f"""# Tabela comparativa dos controladores — item 25

> Arquivo **gerado** por `python -m controle_cpu.comparacao` a partir de `resultados/*.json`.
> Não editar à mão: atualize o JSON do controlador e rode o comando de novo.

Requisitos: {REQUISITOS}.

Convenções (iguais para todos, em `src/controle_cpu/metricas.py`): tr de 10% a 90% e ts na faixa de 2% do
valor final, Mp em relação ao valor final, todos avaliados em [0, 45) s; erro em regime = 25 pp − valor final.
"Pico após 45 s" é o maior desvio da CPU medida em relação a 65%; "Recuperação" é o tempo, após 45 s, até a CPU
voltar em definitivo à faixa 65 ± 0,5%. MG = ∞ indica fase que nunca cruza −180°. "N/A": métrica não aplicável
porque a malha fechada é instável.

## Modelo linear, sem restrições

L_s máx é o limite **solicitado** pelo controlador (300 + u), que pode exceder 1.200 no modelo linear.

{linear}

## Modelo com restrições de atuação

L_s máx é o limite **aplicado** após saturação em [300, 1.200] e arredondamento. MG e MF repetem os valores do
modelo linear contínuo, pois a margem não se define para o sistema saturado.

{restricted}

{chr(10).join(notes) if notes else ""}

## Polos de malha fechada

{chr(10).join(poles) if poles else "Nenhum resultado disponível."}

## Como incluir um controlador

1. Simule com `controle_cpu.malha_fechada.simulate_linear` e `simulate_constrained` (ou função equivalente
   documentada), usando a grade `make_time_grid(ModelParameters())`.
2. Calcule as métricas com `controle_cpu.metricas.performance_summary` e as margens com
   `controle_cpu.metricas.stability_margins`.
3. Grave `resultados/<p|pd|pid>.json` com `controle_cpu.comparacao.salvar_resultado` (veja `resultados/pi.json`).
4. Rode `python -m controle_cpu.comparacao` e faça commit do JSON e desta tabela.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera a tabela comparativa do item 25")
    parser.add_argument("--resultados", type=Path, default=Path("resultados"))
    parser.add_argument("--saida", type=Path, default=Path("docs/tabela_comparativa.md"))
    args = parser.parse_args()
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(build_table(args.resultados), encoding="utf-8")
    print(f"Tabela salva em {args.saida}")


if __name__ == "__main__":
    main()
