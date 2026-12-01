# PID — resultados numéricos gerados

> Gerado por `python -m controle_cpu.controllers.pid_analise`.

Polos filtrados: -1.9796+0.0000j, -0.3186+0.3222j, -0.3186-0.3222j, -0.2165+0.0000j s⁻¹. Margem de fase: 70,75°; margem de ganho: ∞ dB.

| Cenário | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | MF (°) | Limite mín./máx. (req.) | Recuperação após 45 s (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Linear | 5,61 | 8,69 | 0,28 | 0,000 | 70,75 | 672–1089 | 7,45 |
| Restrito | 5,53 | 8,46 | 0,78 | 0,000 | 70,75 | 671–1093 | 7,33 |

No cenário nominal, não houve saturação. O ensaio de windup usa outra referência e não entra na tabela comparativa.
