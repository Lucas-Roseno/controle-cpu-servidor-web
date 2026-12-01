# Comparação e conclusão — itens 25 a 27

**Grupo:** Lucas (modelagem e integração), João Marcelo (P), Ahmed (PI e tabela), Luís Fernando (PD e gráficos) e Arthur Santana (PID e conclusão, responsabilidade originalmente atribuída). Esta consolidação foi preparada a pedido de Lucas para completar a parte teórica. Os parâmetros da planta são hipotéticos; não há medição de servidor real.

## 25. Comparação numérica

A [tabela completa](tabela_comparativa.md) usa a mesma planta, referência de 65%, perturbação de +8 pp em 45 s e horizonte de 90 s para os quatro controladores. `tr`, `ts` e `Mp` são relativos ao valor final da própria resposta antes da perturbação; por isso, valores pequenos de P ou PD **não** significam que a CPU atingiu 65%. Os resultados contínuos lineares e discretos com restrições aparecem em seções distintas.

No cenário restrito nominal:

| Controlador | tr (s) | ts (s) | Mp (%) | Erro de referência (pp) | MF | Limite máx. aplicado | Recuperação após perturbação |
|---|---:|---:|---:|---:|---:|---:|---:|
| P | 4,21 | 10,29 | 2,62 | 13,88 | sem cruzamento de 0 dB | 800 | não retorna |
| PI | 5,60 | 14,90 | 3,92 | ≈ 0 | 66,7° | 1.074 | 7,46 s |
| PD | 3,66 | 5,65 | 1,03 | 16,88 | sem cruzamento de 0 dB | 881 | não retorna |
| PID | 5,53 | 8,46 | 0,78 | ≈ 0 | 70,75° | 1.093 | 7,33 s |

O erro de P e PD excede 1 pp apesar de seus transitórios rápidos. PI e PID atendem aos requisitos a–f neste cenário; ambos exigem ação integral para zerar erro estacionário e rejeitar a perturbação constante. Nenhum controlador impede o salto imediato de +8 pp, pois a perturbação é adicionada na saída. As margens de fase são do **modelo linear contínuo**, mesmo quando aparecem na linha restrita da tabela.

## 26. Respostas no mesmo gráfico

As figuras [resposta e limite](../figures/comparacao_teoria/resposta_comparacao.png), [perturbação](../figures/comparacao_teoria/perturbacao_comparacao.png) e [métricas](../figures/comparacao_teoria/metricas_comparacao.png) foram geradas com os quatro módulos `simular_adotado`. P e PD estabilizam abaixo da referência e não recuperam a faixa de 65 ± 0,5%; PI e PID voltam a ela. O gráfico de limite permite ver que os quatro controladores adotados ficam entre 300 e 1.200 requisições no cenário nominal. Isso não autoriza extrapolar a outras referências ou perturbações.

## 27. Escolha justificada

**Recomendação para o modelo didático nominal: PID filtrado com anti-windup.** Frente ao PI restrito, o PID reduz a acomodação de 14,90 para 8,46 s, o sobressinal de 3,92% para 0,78% e a recuperação de 7,46 para 7,33 s. A margem de fase calculada sobe de 66,7° para 70,75°. O maior limite aplicado aumenta de 1.074 para 1.093 requisições, ainda 107 abaixo do teto. O PID paga por isso com mais estados e parâmetros: filtro derivativo e proteção contra windup. O PI continua sendo alternativa mais simples que também atende todos os requisitos nominais; se ruído, atraso ou incerteza de planta forem relevantes, uma decisão real exigirá identificação e ensaios adicionais antes de preferir a ação derivativa.

O P e o PD adotados são estáveis e respeitam os limites, mas deixam erros de regime de 13,88 e 16,88 pp respectivamente. Portanto, **não** atendem à precisão exigida. O PID selecionado atende aos itens a–f apenas nas condições explicitamente simuladas, e a simulação não representa um servidor real.

## Reprodução dos itens 25 e 26

```bash
PYTHONPATH=src python3 -m controle_cpu.controllers.pid_analise
PYTHONPATH=src python3 -m controle_cpu.comparacao
PYTHONPATH=src python3 -m controle_cpu.graficos_comparativos --figures figures/comparacao_teoria
PYTHONPATH=src python3 -m pytest -q
```
