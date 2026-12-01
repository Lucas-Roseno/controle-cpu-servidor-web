# Controlador PID — itens 16 a 24

Responsabilidade prevista: Arthur Santana (Integrante 5). Esta seção foi preparada para completar a entrega teórica a pedido de Lucas. A planta e as unidades são as de [modelagem.md](../modelagem.md); os números abaixo são reproduzidos por `python -m controle_cpu.controllers.pid_analise` e detalhados em [pid_resultados.md](pid_resultados.md). Os parâmetros são hipotéticos.

## 16. Requisitos e estratégia

O degrau de referência é de 25 pp (40% para 65% de CPU); a perturbação de +8 pp entra **na saída da planta** em 45 s. Avaliamos subida 10–90% ≤ 8 s, acomodação em 2% ≤ 18 s, sobressinal ≤ 10%, erro em regime ≤ 1 pp, margem de fase preferencial ≥ 45° e limite solicitado de 300 a 1.200 requisições. O PID inclui integral para eliminar erro de regime e derivada filtrada para alterar o transitório sem ganho infinito em alta frequência.

## 17. Funções de transferência

Com `G(s) = 0,04/(6s² + 5s + 1)` e `z = y + d`, usamos

```text
C(s) = Kp + Ki/s + Kd·s/(Tf·s + 1)
     = [(Kp·Tf + Kd)s² + (Kp + Ki·Tf)s + Ki] / [s(Tf·s + 1)]
L(s) = C(s)G(s);  T(s) = L(s)/(1+L(s));  S(s) = 1/(1+L(s))
Z(s) = T(s)R(s) + S(s)D(s);  U(s) = C(s)S(s)[R(s)-D(s)]
```

`Kp` tem unidade req/pp, `Ki` req/(pp·s), `Kd` req·s/pp e `Tf` s. O PID ideal (`Tf = 0`) é impróprio; o filtro `Tf = 0,5 s` torna a função própria e limita o ganho derivativo em alta frequência. Para os ganhos adotados `Kp = 26`, `Ki = 6,6`, `Kd = 2`:

```text
C(s) = (15s² + 29,3s + 6,6)/(0,5s² + s)
Δf(s) = 3s⁴ + 8,5s³ + 6,1s² + 2,172s + 0,264
T(s) = (0,6s² + 1,172s + 0,264)/Δf(s)
S(s) = (3s⁴ + 8,5s³ + 5,5s² + s)/Δf(s)
```

O polo extra em `Δf` vem do filtro; os polos alocados no PID ideal não devem ser confundidos com os polos do circuito filtrado.

## 18. Alocação de polos, ganhos e estabilidade

Para o PID ideal, a equação característica é `6s³ + (5 + 0,04Kd)s² + (1 + 0,04Kp)s + 0,04Ki`. Igualando com `6(s+p₃)(s²+2σs+ωn²)` e `ωn = σ/ζ`, obtemos:

```text
Kd = [6(2σ+p₃) - 5]/0,04
Kp = [6(ωn²+2σp₃) - 1]/0,04
Ki = 6ωn²p₃/0,04
```

O projeto escolheu um par de polos com `σ ≈ 0,3154 s⁻¹`, `ζ ≈ 0,6987` e polo real `−p₃ ≈ −0,2159 s⁻¹`. A comparação de candidatos no simulador comum levou aos ganhos arredondados acima; a equação ideal resultante tem polos `−0,3154 ± j0,3230` e `−0,2159 s⁻¹`. O par é mais rápido que `4/18 = 0,222 s⁻¹` na aproximação por envelope, mas o desempenho final é aferido pela simulação da transferência **filtrada**, que inclui zeros.

Com `Tf = 0,5 s`, os polos reais da malha fechada são `−1,9796`, `−0,2165` e `−0,3186 ± j0,3222 s⁻¹`. Todos estão no semiplano esquerdo. A primeira coluna de Routh para `Δf` é `3; 8,5; 5,3334; 1,7513; 0,264`, toda positiva. Não há cancelamento exato presumido nem inferência de desempenho apenas a partir dos polos.

## 19. LGR compensado

O [LGR do PID filtrado](../../figures/pid/lgr_pid.png) varia um fator escalar `λ ≥ 0` multiplicando o controlador inteiro `C(s)`, mantendo a proporção entre `Kp`, `Ki` e `Kd`. Em `λ = 0`, os ramos partem dos polos da planta (`−1/2` e `−1/3`), do integrador (`0`) e do filtro (`−2 s⁻¹`). Em `λ = 1`, passam pelos quatro polos adotados acima. O gráfico marca esses polos e permite distinguir o LGR do PID filtrado da alocação cúbica usada para iniciar a sintonia.

## 20. Resposta ao degrau de referência

| Cenário | Subida 10–90% | Acomodação 2% | Sobressinal | Erro em regime | CPU final antes de 45 s |
|---|---:|---:|---:|---:|---:|
| Linear | 5,61 s | 8,69 s | 0,28% | 0 pp | 65% |
| Restrito (`Ts = 0,1 s`) | 5,53 s | 8,46 s | 0,78% | ≈ 0 pp | ≈ 65% |

Os indicadores são medidos na variação incremental até antes de 45 s; a [figura de resposta](../../figures/pid/resposta_pid.png) mostra a CPU absoluta em %. A integral garante `T(0)=1` quando a malha é estável e o equilíbrio é fisicamente viável. No instante do degrau de perturbação, a CPU sobe de aproximadamente 65% para 73%; esse salto direto é consequência de `S(∞)=1`.

## 21. Bode e margens

O [Bode de `L(s)`](../../figures/pid/bode_pid.png) dá frequência de cruzamento de ganho `ωc ≈ 0,262 rad/s` e margem de fase `70,75°`, acima da preferência de 45°. A fase não cruza −180° em frequência finita no intervalo analisado; a margem de ganho é infinita para esta malha. Essas margens pertencem ao **modelo linear contínuo**; não são margens do sistema saturado.

## 22. Esforço, saturação, inteiro, filtro e windup

No cenário nominal, o limite solicitado linear varia aproximadamente entre **672 e 1.089 requisições**. Na simulação discreta com saturação e arredondamento, o limite aplicado fica entre **671 e 1.093**. Não há saturação nominal. O comando inicial discreto é `25[26 + 2/(0,5+0,1)] ≈ 733` requisições incrementais (`L_s ≈ 1.033`), dentro da faixa. A derivada filtrada por Euler regressivo usa `D[k] = [Tf·D[k−1] + Kd(e[k]−e[k−1])]/(Tf+Ts)`. A integral usa Euler progressivo e **integração condicional**: congela somente quando o comando está saturado e o erro o empurraria ainda mais para fora da faixa.

O [ensaio adicional de windup](../../figures/pid/windup_pid.png) usa referência de 80% até 30 s, depois 65%, além da perturbação original em 45 s. Essa referência excede o cenário nominal e força saturação. Sem anti-windup, a integral acumulada mantém o comando desejado acima do teto por mais tempo e a CPU permanece mais alta após a redução da referência. Com integração condicional, a recuperação começa mais cedo. O ensaio demonstra o mecanismo; suas métricas **não** substituem a tabela nominal dos itens 20 e 25.

## 23. Rejeição da perturbação

A perturbação é aditiva na saída e permanece de 45 a 90 s. O salto inicial é aproximadamente 8 pp para ambos os cenários; o PID não pode antecipá-lo. A ação integral leva `S(0)=0` e remove o efeito constante em regime quando há margem de atuação. A CPU retorna à faixa de 65 ± 0,5% em **7,45 s** no modelo linear e **7,33 s** no discreto. O erro em 90 s é inferior a `0,001 pp` em módulo. A [figura da perturbação](../../figures/pid/perturbacao_pid.png) mostra a recuperação.

## 24. Limites e condições de validade

O PID **atende a–f no cenário nominal** em ambos os modelos. O resultado depende dos parâmetros didáticos, amostragem de 0,1 s e medição ideal. O filtro evita derivada ideal imprópria, mas ruído, atraso, variação de carga, dinâmica não modelada e saturação prolongada podem alterar estabilidade e desempenho. A margem de fase da aproximação linear não garante estabilidade em qualquer condição saturada. A análise do ensaio de estresse mostra por que o anti-windup importa, sem prometer que todas as referências sejam alcançáveis: com `u ≤ 900`, a CPU estacionária sem perturbação não pode exceder `40 + 0,04·900 = 76%` neste modelo.

## Reprodução

```bash
PYTHONPATH=src python3 -m controle_cpu.controllers.pid_analise
PYTHONPATH=src python3 -m controle_cpu.comparacao
PYTHONPATH=src python3 -m controle_cpu.graficos_comparativos --figures figures/comparacao_teoria
```
