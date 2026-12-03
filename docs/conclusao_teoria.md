# Comparação e conclusão — itens 25 a 27

**Grupo:** Lucas Roseno (modelagem e integração), João Marcelo (P), Ahmed (PI e tabela), Luiz Fernando (PD e gráficos) e Arthur Santana (PID e conclusão, responsabilidade originalmente atribuída). Os parâmetros da planta são hipotéticos; não há medição de servidor real.

## 25. Comparação numérica

A [tabela completa](tabela_comparativa.md) usa a mesma planta, referência de 65%, perturbação de +8 pp em 45 s e horizonte de 90 s para os quatro controladores. `tr`, `ts` e `Mp` são relativos ao valor final da própria resposta antes da perturbação; por isso, valores pequenos de P ou PD **não** significam que a CPU atingiu 65%. Os resultados contínuos lineares e discretos com restrições aparecem em seções distintas.

No cenário restrito nominal (`Ts = 0,1 s`, saturação em 300–1.200 e limite inteiro):

| Controlador | Ganhos | tr (s) | ts (s) | Mp (%) | Erro de referência (pp) | MF | Limite máx. aplicado | Recuperação após perturbação |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| P | Kp = 20 | 4,21 | 10,29 | 2,62 | 13,88 | sem cruzamento de 0 dB | 800 | não retorna |
| PI | Kp = 24; Ki = 6,4 | 5,65 | 8,55 | 1,47 | ≈ 0 | 69,6° | 1.076 | 7,54 s |
| PD | Kp = 12; Td = 1,5; N = 1 | 3,66 | 5,65 | 1,03 | 16,88 | sem cruzamento de 0 dB | 881 | não retorna |
| PID | Kp = 26; Ki = 7,2; Kd = 10; Tf = 1,25 | 5,41 | 8,20 | 1,85 | ≈ 0 | 70,7° | 1.146 | 7,13 s |

O erro de P e PD excede 1 pp apesar de seus transitórios rápidos. PI e PID atendem aos requisitos a–f; ambos exigem ação integral para zerar o erro estacionário e rejeitar a perturbação constante. Nenhum controlador impede o salto imediato de +8 pp, pois a perturbação é adicionada na saída. As margens de fase são do **modelo linear contínuo**, mesmo quando aparecem na linha restrita da tabela.

## 26. Respostas no mesmo gráfico

As figuras [resposta e limite](../figures/comparacao/resposta_comparacao.png), [perturbação](../figures/comparacao/perturbacao_comparacao.png) e [métricas](../figures/comparacao/metricas_comparacao.png) foram geradas com os quatro módulos `simular_adotado`. P e PD estabilizam abaixo da referência e não recuperam a faixa de 65 ± 0,5%; PI e PID voltam a ela, com curvas quase sobrepostas. O gráfico de limite mostra que os quatro controladores adotados ficam entre 300 e 1.200 requisições no cenário nominal. Isso não autoriza extrapolar para outras referências ou perturbações.

## 27. Escolha justificada

**Recomendação para o modelo didático nominal: PI com integração condicional (`Kp = 24 req/pp`, `Ki = 6,4 req/(pp·s)`).**

1. **Atende a todos os requisitos** com folga: acomodação de 8,55 s (meta 18 s), sobressinal de 1,47% (meta 10%), erro nulo, MF de 69,6° e limite máximo de 1.076 requisições (124 abaixo do teto).
2. **A derivada não traz ganho relevante nesta planta**, e isso está demonstrado na [seção do PID](controladores/pid.md):
   - Com `0 ≤ u ≤ 900`, nenhum controlador acomoda em 65% (faixa de 2%) antes de 5,85 s (Teorema 1). O equilíbrio em 65% já consome 625 das 900 requisições disponíveis.
   - O salto do comando limita o ganho de alta frequência a `C(∞) ≤ 36 req/pp`, e com isso o avanço de fase da derivada fica abaixo de 10° (Proposição 2).
   - Polos mais rápidos que os adotados levam o limite solicitado acima de 1.200 e, com saturação, não melhoram a acomodação.
3. **O PID adotado fica praticamente empatado com o PI**: ganha 0,35 s na acomodação e 0,41 s na recuperação, mas tem sobressinal um pouco maior (1,85% contra 1,47%), 70 requisições a menos de folga de atuação, cerca de 40% mais ruído no comando (com ruído hipotético de 0,2 pp) e dois parâmetros a mais (`Kd` e `Tf`). A robustez a ±20% nos parâmetros é equivalente.
4. **Viabilidade de implementação** pesa a favor do PI: menos estados, sem filtro derivativo, menor sensibilidade a ruído de medição e o mesmo anti-windup simples.

O PID continua sendo uma solução válida, que atende a–f. Seria preferível apenas se o atuador tivesse mais folga acima do equilíbrio (por exemplo, um limite máximo de concorrência maior), caso em que polos mais rápidos se tornariam viáveis.

O P e o PD adotados são estáveis e respeitam os limites, mas deixam erros de regime de 13,88 e 16,88 pp, respectivamente. Portanto, **não** atendem à precisão exigida (itens 10 e 24 das respectivas seções). As conclusões valem apenas nas condições simuladas, e a simulação não representa um servidor real: uma decisão em produção exigiria identificação experimental e ensaios com ruído e atraso.

## Reprodução dos itens 25 e 26

```bash
.venv/bin/python -m controle_cpu.controllers.pi_analise
.venv/bin/python -m controle_cpu.controllers.pid_analise
.venv/bin/python -m controle_cpu.comparacao
.venv/bin/python -m controle_cpu.graficos_comparativos
.venv/bin/python -m pytest -q
```
