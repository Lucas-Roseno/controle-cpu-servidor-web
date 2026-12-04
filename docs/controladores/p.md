# Controlador P — itens 6 a 24

Responsável: Integrante 2. Usa a planta de [modelagem.md](../modelagem.md):

```text
G(s) = Y(s)/U(s) = 0,04/[(2s+1)(3s+1)] = 0,04/(6s² + 5s + 1)   [pp/requisição]
```

A saída medida é `z = y + d`, com `d = 8·H(t−45)` pp aditiva na saída. O comando `u` é o incremento do limite de concorrência, com `L_s = 300 + u` e `0 ≤ u ≤ 900`. Os números desta seção vêm de `python -m controle_cpu.controllers.p_analise`. As tabelas completas estão em [p_resultados.md](p_resultados.md) e as figuras, em [`figures/p/`](../../figures/p/).

**Resultado central.** O controlador proporcional atende a, b, c, e e f, mas **não atende o requisito d** (erro ≤ 1 pp). O item 24 formaliza a incompatibilidade entre d e c no modelo linear sem saturador: o valor adotado é `Kp = 20 req/pp`, que entrega um erro de regime de 13,89 pp, estabilizando a CPU em 51,11% (antes da perturbação) em vez de 65%.

## 6. Malha fechada e equação característica

Com realimentação unitária negativa:

```text
T(s) = Z(s)/R(s) = Kp·G(s)/(1 + Kp·G(s)) = 0,04Kp / (6s² + 5s + 1 + 0,04Kp)
Δ(s) = 6s² + 5s + (1 + 0,04Kp) = 0
```

A malha permanece de segunda ordem para qualquer Kp finito e positivo (o P não adiciona polos nem zeros).

## 7. Estabilidade por Routh-Hurwitz

Como a equação é de 2ª ordem, basta ter todos os coeficientes positivos:

| Linha | Coluna 1 | Coluna 2 |
|---|---|---|
| s² | 6 | 1 + 0,04Kp |
| s¹ | 5 | 0 |
| s⁰ | 1 + 0,04Kp | |

**Condição:** `Kp > −25`. Como o enunciado exige `Kp > 0` (comando faz sentido físico só no incremento positivo), a malha é **assintoticamente estável para todo Kp > 0**. Com `Kp = 20`, a primeira coluna é `6; 5; 1,8` — todos positivos.

## 8. Faixa de Kp para resposta não oscilatória

Discriminante da equação característica:

```text
Δ = 25 − 24(1 + 0,04Kp) = 1 − 0,96Kp ≥ 0  ⇔  Kp ≤ 1/0,96 ≈ 1,0417
```

- `Kp ≤ 1,0417`: dois polos reais ⇒ resposta sobreamortecida ou criticamente amortecida.
- `Kp = 1,0417`: polo duplo em −5/12 ⇒ ζ = 1, resposta crítica (`ts` mínimo não oscilatório).
- `Kp > 1,0417`: par complexo conjugado com parte real fixa em −5/12 s⁻¹; o sistema oscila.

## 9. Influência de Kp em ωₙ e ζ

Dividindo a equação característica `6s² + 5s + (1+0,04Kp) = 0` por `6` para pôr na forma canônica `s² + 2ζωₙ s + ωₙ² = 0`, identifica-se `ωₙ² = (1+0,04Kp)/6` e `2ζωₙ = 5/6`. Logo:

```text
ωₙ(Kp) = √[(1 + 0,04Kp)/6]           ζ(Kp) = 5/(12·ωₙ(Kp))
```

- ωₙ cresce monotonicamente com Kp (de `1/√6 ≈ 0,408` em Kp = 0 para o infinito).
- ζ cai monotonicamente, cruza 1 em Kp = 1,0417 e cruza 0,591 em Kp ≈ 49,52.
- A parte real dos polos dominantes fica **fixa em −5/12** para todo Kp > 1,0417, pois é determinada apenas pelo coeficiente de `s¹` (que o P não altera).

![Influência de Kp](../../figures/p/influencia_kp_p.png)

Essa é a observação estrutural mais importante: **nenhum valor de Kp faz o modo mais lento decair mais rápido que `exp(−5t/12)`**, e a estimativa pela envoltória é `ts ≈ 4·12/5 = 9,6 s` para qualquer `Kp > 1,0417`. O `ts` simulado varia em torno dela; o menor valor, cerca de 6,8 s, ocorre em `Kp ≈ 17,5`, quando o sobressinal ainda cabe na faixa de 2%.

## 10. Limitações do P

- **Erro em regime.** Como a malha é tipo 0, `T(0) = 0,04Kp/(1 + 0,04Kp) < 1`. Para degrau de referência `r = 25 pp`, `e∞ = r/(1 + 0,04Kp)`. Nenhum Kp finito zera o erro.
- **Rejeição de perturbação.** A função sensibilidade `S(s) = 1/(1 + Kp·G(s))` tem `S(0) = 1/(1 + 0,04Kp) = e∞/r`. Portanto o erro causado por degrau de perturbação na saída `d₀ = 8 pp` é `d₀/(1 + 0,04Kp)`. Também não se anula.
- **Pico da perturbação.** Em `t = 45⁺`, `S(∞) = 1`: a CPU salta exatamente 8 pp. Como `G` é estritamente própria, **nenhum controlador causal** elimina esse pico instantâneo.

## 11. a 14. LGR, polos de malha fechada e e_ss para vários Kp

Partida: dois polos reais em `−1/3` e `−1/2`. O LGR tem dois ramos no eixo real para `Kp ≤ 1,0417`. Em `Kp = 1,0417`, os ramos se encontram no **ponto de separação em `s = −5/12`** (obtido de `dK/ds = 0` em `K = −1/G(s) = −(6s² + 5s + 1)/0,04`). Para `Kp > 1,0417`, os ramos saem do eixo real com parte real fixa em −5/12 e seguem para o infinito pelas assíntotas ±90° (ângulo de `(2k + 1)·180°/(n − m)` com `n − m = 2`).

![LGR do P](../../figures/p/lgr_p.png)

| Kp | Polos de MF (s⁻¹) | ωₙ (rad/s) | ζ | Regime | e∞ (pp) |
|---|---|---|---|---|---|
| 0,5 | −0,477; −0,357 | 0,412 | 1,011 | sobreamortecido | 24,51 |
| 1,0417 | −0,417 (duplo) | 0,417 | 1,000 | crítico | 24,00 |
| 5 | −0,417 ± j0,162 | 0,447 | 0,932 | subamortecido | 20,83 |
| 20 (adotado) | −0,417 ± j0,356 | 0,548 | 0,761 | subamortecido | 13,89 |
| 100 | −0,417 ± j0,8122 | 0,9129 | 0,4564 | subamortecido | 5,00 |
| 600 | −0,417 ± j1,998 | 2,041 | 0,204 | muito subamortecido | 1,00 |

Observação crítica: a **parte real dos polos dominantes é fixa em −5/12** assim que `Kp > 1,0417`. Aumentar Kp só acrescenta oscilação e não acelera o decaimento do envelope.

## 15. Impossibilidade do ajuste exclusivo

As duas exigências numéricas do enunciado restringem Kp a faixas disjuntas:

- **Sobressinal ≤ 10%** exige `ζ ≥ 0,591` ⇒ `Kp ≤ 49,52 req/pp`.
- **Erro em regime ≤ 1 pp** exige `Kp ≥ 600 req/pp`.

Como `49,52 < 600`, nenhum P cumpre c e d simultaneamente. Esse resultado é uma consequência direta do item 10 e será formalizado como Lema de incompatibilidade no item 24.

## 16. Requisitos e sua tradução para o plano s

| Requisito | Tradução usada no projeto |
|---|---|
| a. `tr` (10–90%) ≤ 8 s | `tr ≈ (1 − 0,4167ζ + 2,917ζ²)/ωₙ ≤ 8`, conferido por simulação |
| b. `ts` (2%) ≤ 18 s | `ts ≈ 4/σ ≤ 18` ⇒ `σ ≥ 4/18 ≈ 0,222 s⁻¹`. Com Kp > 1,0417, σ = 5/12 ≈ 0,417 atende com folga |
| c. `Mp` ≤ 10% | `ζ ≥ 0,591` ⇒ `Kp ≤ 49,52 req/pp` |
| d. Erro ≤ 1 pp | Malha tipo 0: `e∞ = 25/(1 + 0,04Kp) ≤ 1` ⇒ **`Kp ≥ 600 req/pp`** |
| e. MF ≥ 45° | No modelo linear, `|L(jω)| = 0,04Kp/|jω−p₁||jω−p₂|`. Para `Kp ≤ 25`, `|L| < 1` em toda frequência ⇒ **não há cruzamento de 0 dB**, e a MF clássica não está definida; a robustez é dada pela **margem de módulo** `1 − ‖L‖∞ = 1 − 0,04Kp`. Para Kp maior, há ωc e a MF é finita (item 21) |
| f. 300 ≤ `L_s` ≤ 1.200 (comando linear sem saturação) | Pelo teorema do valor inicial, `u(0⁺) = 25·Kp ≤ 900` ⇒ `Kp ≤ 36`. Para evitar `L_s < 300` após a perturbação, `25·Kp/(1 + 0,04Kp) − 8·Kp ≥ 0` ⇒ `Kp ≤ 53,125`. O primeiro domina |

As faixas se cruzam apenas em **a–c, e, f ⇒ Kp ∈ (0; 36]** (a e b são confortáveis para qualquer Kp subamortecido). O requisito d sozinho exige `Kp ≥ 600`, incompatível com f.

## 17. Funções de transferência

Com `Kp` genérico:

```text
C(s) = Kp
L(s) = C(s)G(s) = 0,04Kp/(6s² + 5s + 1)
T(s) = Z(s)/R(s) = 0,04Kp/(6s² + 5s + 1 + 0,04Kp)
S(s) = Z(s)/D(s) = (6s² + 5s + 1)/(6s² + 5s + 1 + 0,04Kp)
U(s) = Kp·S(s)[R(s) − D(s)]
```

Com `Kp = 20`:

```text
C(s) = 20
T(s) = 0,8/(6s² + 5s + 1,8)
S(s) = (6s² + 5s + 1)/(6s² + 5s + 1,8)
```

Equação característica: **`6s² + 5s + 1,8 = 0`** ⇒ polos em `−0,4167 ± j0,3555` s⁻¹, com `ωₙ = 0,548 rad/s` e `ζ = 0,761`. `T(0) = 0,444`: a CPU em regime atinge `40 + 25·0,444 = 51,11%`.

## 18. Escolha dos ganhos

Três cenários representativos, derivados dos itens 15 e 16:

- **Kp = 20** — conservador: `Mp = 2,5%`, `ts = 10,3 s`, sem saturação, `L_s ∈ [418; 800]`. Erro de regime 13,89 pp.
- **Kp = 49,52** — no limite do requisito c: `Mp = 10%`, `L_s ∈ [319; 1.538]` (viola f no modelo linear).
- **Kp = 600** — no limite do requisito d: `Mp = 51,9%` (viola c), `L_s ∈ [−6.567; 15.300]` (viola f brutalmente), `MF ≈ 24,0°` em ωc ≈ 1,95 rad/s (viola e).

Entre eles, **Kp = 20** é o único compatível com a, b, c, e e f no modelo linear. Alternativas comparadas:

| Projeto | Kp | tr (s) | ts (s) | Mp (%) | e∞ (pp) | L_s máx | Atende a–f? |
|---|---|---|---|---|---|---|---|
| Kp = 0,5 (lento) | 0,5 | 8,27 | 14,4 | 0,00 | 24,5 | 312 | **não** (a, d) |
| Kp = 1,0417 (ζ = 1) | 1,04 | 8,06 | 14,0 | 0,00 | 24,0 | 326 | **não** (a, d) |
| **Adotado Kp = 20** | **20** | **4,25** | **10,27** | **2,52** | **13,89** | **800** | **a, b, c, e, f sim; d não** |
| Kp = 36 (satura no limite) | 36 | 3,12 | 9,42 | 6,64 | 10,25 | 1.200 | **não** (d) |
| Kp = 49,52 (limite c) | 49,52 | 2,60 | 8,41 | 10,00 | 8,39 | 1.538 | **não** (d, f) |
| Kp = 600 (limite d) | 600 | 0,60 | 8,40 | 51,86 | 1,00 | 15.300 | **não** (c, e, f) |

Por que `Kp = 20` e não `Kp = 36` (que também cumpre a–c, e, f):

- Em `Kp = 36`, o comando linear bate exatamente em 1.200 req no instante inicial. Qualquer erro de modelagem ou excursão transitória empurra para a saturação; como o P não tem windup, o efeito seria só perder a resposta instantânea.
- `Kp = 20` deixa 400 req de margem (`L_s ≤ 800`) e preserva `ζ = 0,76`, bem acima do mínimo `0,591`. Robustez a ±20% nos parâmetros da planta: pior caso `ts = 11,5 s`, `Mp = 3,5%`, `e∞ ≤ 15,2 pp` (ver [p_resultados.md](p_resultados.md)).
- O erro de regime não melhora significativamente entre Kp = 20 e Kp = 36 (13,89 → 10,25 pp), muito aquém da faixa de 1 pp. Não compensa trocar a folga de atuação por um ganho pouco mais agressivo quando o requisito d não é alcançável.

![Espaço de projeto](../../figures/p/espaco_projeto_p.png)

## 19. LGR do sistema compensado

É o mesmo do item 11, parametrizado por Kp. Os polos adotados (`−0,417 ± j0,356`) estão **dentro da região desejada** `ζ ≥ 0,59 ∧ σ ≥ 4/18`. Os polos de `Kp = 49` ficam na fronteira de `ζ = 0,591` (requisito c). Os polos de `Kp = 600` estão muito longe dessa região (ζ ≈ 0,20), com sobressinal superior a 50%.

## 20. Resposta ao degrau de 25 pp (40% → 65%)

| Indicador | Linear | Restrito (Ts = 0,1 s, saturação, inteiro) | Requisito |
|---|---|---|---|
| Tempo de subida | 4,25 s | 4,21 s | ≤ 8 s |
| Tempo de acomodação (2%) | 10,27 s | 10,29 s | ≤ 18 s |
| Sobressinal | 2,52% | 2,62% | ≤ 10% |
| Valor final | 51,11% | 51,11% | 65% (requisito d) |
| Erro em regime | 13,89 pp | 13,88 pp | ≤ 1 pp |

Na escala absoluta, a CPU parte de 40%, cruza o pico de **51,89% em t ≈ 6,9 s** (`Mp = 2,52%` sobre o valor final 51,11%) e permanece nessa faixa. Os indicadores de `tr`, `ts` e `Mp` **são medidos em relação ao valor final da própria malha**, e não em relação a 65% — o P nunca atinge a referência.

![Resposta do P](../../figures/p/resposta_p.png)

## 21. Bode e margens

```text
∠L(jω) = −arctan(2ω) − arctan(3ω)   ∈ (−180°; 0°] para ω finito
```

A fase nunca cruza −180° ⇒ **MG = ∞** para todo `Kp > 0`. Quanto à margem de fase, `|L(jω)| = 0,04Kp/|(2jω + 1)(3jω + 1)|` tem máximo em ω = 0: `|L(0)| = 0,04Kp`. Enquanto `0,04Kp ≤ 1` (isto é, **Kp ≤ 25**), `|L| < 1` em toda frequência finita e **não há cruzamento de 0 dB**; a definição clássica de MF usa esse ponto, por isso a MF clássica **não está definida** aqui. A robustez em módulo deve ser medida pela **margem de módulo** `1 − ‖L‖∞`.

- Para o `Kp = 20` adotado: `‖L‖∞ = |L(0)| = 0,8`, portanto **margem de módulo = 0,20**, equivalente a `20·log₁₀(1/0,8) ≈ 1,94 dB` de folga antes do primeiro cruzamento de 0 dB. O requisito e é atendido (não há cruzamento, portanto nenhum ponto de operação com MF < 45°).
- Para `Kp = 49`, `|L(0)| = 1,96`; o cruzamento de 0 dB ocorre em ωc ≈ 0,392 rad/s, onde a fase é `−87,7°`, então MF ≈ `92,3°`, ainda muito acima de 45°.
- A MF vale exatamente 45° quando o cruzamento ocorre em ω = 1 rad/s (fase −135°), isto é, `0,04Kp = |(2j + 1)(3j + 1)| = √50` ⇒ `Kp ≈ 176,8`. Acima disso, a MF cai abaixo de 45°. O projeto escolhido fica longe desse regime.

![Bode do P](../../figures/p/bode_p.png)

## 22. Esforço de controle, saturação e arredondamento

**Limite solicitado no modelo linear.** Com `Kp = 20` e `r = 25 pp`, o comando tem três momentos:

- Em `t = 0⁺`, `u = Kp·25 = 500` ⇒ `L_s = 800`.
- Em regime antes da perturbação, `u = 500·(1 − k·Kp/(1 + k·Kp)) = 500/1,8 = 277,78` ⇒ `L_s ≈ 578`. (Pelo teorema do valor final, `U(∞)/R = Kp·S(0) = 20/1,8`.)
- Em `t = 45⁺`, o erro cai 8 pp, e o comando cai `Kp·8 = 160` ⇒ `u ≈ 117,78` e `L_s ≈ 418` (mínimo). Em regime depois, o erro é 9,44 pp e `u = 20·9,44 ≈ 188,89` ⇒ `L_s ≈ 489`.

Assim, **`L_s ∈ [418; 800] ⊂ [300; 1.200]`**: o P adotado **não satura**, e o modelo restrito acompanha o linear. A diferença máxima entre eles é de 0,04 pp, originada apenas do período de amostragem e do arredondamento.

**Implementação restrita.** Em cada período `Ts = 0,1 s`, o controlador executa:

1. `e = 25 − z`;
2. `v = Kp·e`;
3. `L = 300 + v`;
4. satura `L` em [300, 1.200];
5. arredonda `L` para inteiro.

**Sem integrador, não há windup.** O controlador reage instantaneamente ao erro medido, sem acumular estado. Isso é uma virtude de robustez: eliminar essa complexidade dispensa anti-windup e torna a implementação trivial. A contraparte é o erro de regime estrutural.

**Arredondamento.** Uma requisição equivale a 0,04 pp, 25 vezes menos que a tolerância de 1 pp (não atingida). Em relação ao mesmo P sem arredondamento, o desvio máximo é de **0,009 pp**.

**Período de atualização.** O desempenho é insensível a Ts no regime de interesse:

| Ts | 0,1 s | 0,5 s | 1,0 s | 2,0 s |
|---|---|---|---|---|
| Mp (%) | 2,52 | 3,02 | 3,69 | 5,11 |
| ts (s) | 10,27 | 10,42 | 11,00 | 12,02 |

Qualquer período de atualização testado atende aos requisitos a, b, c. Recomenda-se `Ts ≤ 0,5 s`, confortável para a dinâmica dominante `ωₙ = 0,55 rad/s`.

## 23. Rejeição da perturbação de +8 pp

```text
Z(s)/D(s) = S(s) = (6s² + 5s + 1)/(6s² + 5s + 1,8)
```

- **S(∞) = 1**: no instante `t = 45 s`, a perturbação eleva a CPU em **8 pp**, de cerca de **51,11% para 59,11%**. A planta estritamente própria não reage instantaneamente para compensar esse salto.
- **S(0) = 1/(1 + k·Kp) = 1/1,8 = 0,556**: em regime após a perturbação, a CPU estabiliza em `40 + 25·(0,8/1,8) + 8·(1/1,8) = 55,56%`. Dos 8 pp injetados, permanecem **4,44 pp** e a realimentação rejeita **3,56 pp**. O erro em relação à referência cai de 13,89 pp para 9,44 pp.

  **Observação importante (parecer docente §3.8):** essa redução aparente do erro **não é mérito do controlador**. Ela ocorre apenas por coincidência de sinal: a perturbação é positiva (`+8 pp`) e a CPU estava abaixo da referência, então os dois efeitos se compensam parcialmente. Uma perturbação negativa de igual magnitude (`−8 pp`) **aumentaria** o erro para `13,89 + 8·0,556 = 18,33 pp`. O comportamento intrínseco do P é dado por `|S(0)|`, não pela diferença entre erros de antes e depois.
- O P adotado **não retorna** à faixa 65 ± 0,5%. O tempo de recuperação não é definido (o sinal termina fora da faixa). Essa também é uma manifestação do item 10.
- Para comparar somente a rejeição da perturbação, mantenha em malha aberta o comando que sustentava **51,11%** antes de 45 s (`u ≈ 277,78`). Sem realimentação, a CPU terminaria em **59,11%**; com o P, termina em **55,56%**. A diferença é **3,56 pp**, ou **44,4%** dos 8 pp injetados. O cenário de malha aberta com `u = 625` tem outro ponto de partida (65%) e termina em 73%.

![Perturbação](../../figures/p/perturbacao_p.png)

## 24. Limitações matemáticas do P

As limitações se condensam em dois lemas analíticos e um teorema de incompatibilidade.

**Lema 1 (sobressinal).** `Mp ≤ 10%` ⇔ `ζ(Kp) ≥ 0,591155…` ⇔ `Kp ≤ 49,52 req/pp` (aproximadamente).

*Demonstração.* Para o sistema de segunda ordem sem zeros, `Mp = 100·exp[−πζ/√(1−ζ²)]` quando `0 < ζ < 1`. O limite de 10% dá `ζ = −ln(0,1)/√[π² + ln²(0,1)] ≈ 0,591155`. Como `ζ(Kp) = 5/[12·√((1 + 0,04Kp)/6)]` decresce com `Kp`, resolver essa igualdade dá `Kp ≈ 49,5188`. Assim, `Mp ≤ 10%` exige `Kp ≤ 49,52` (arredondado). ∎

**Lema 2 (erro em regime).** `|e∞| ≤ 1 pp` ⇔ `Kp ≥ 600 req/pp`.

*Demonstração.* Como a malha é tipo 0, `e∞ = 25/(1 + 0,04Kp)`. `e∞ ≤ 1` ⇔ `25 ≤ 1 + 0,04Kp` ⇔ `Kp ≥ 600`. ∎

**Teorema de incompatibilidade (itens 15, 24).** Não existe `Kp > 0` que satisfaça simultaneamente os requisitos c e d do item 16.

*Demonstração.* Pelo Lema 1, c ⇒ `Kp ≤ 49,52` aproximadamente. Pelo Lema 2, d ⇒ `Kp ≥ 600`. Como `49,52 < 600`, a intersecção é vazia. ∎

Métricas não aplicáveis ou que não restringem:

- **MG = ∞** para todo Kp > 0 (fase > −180° em toda frequência finita).
- **MF clássica não está definida** para `Kp ≤ 25`, porque `|L(jω)| < 1` em toda frequência (sem cruzamento de 0 dB). Para `Kp = 20`, margem de módulo = 1,94 dB.
- **Recuperação da perturbação**: indefinida — a CPU termina fora da faixa de ±0,5% da referência.

Outras limitações demonstradas:

1. **Rapidez limitada estruturalmente.** A parte real dominante é fixa em −5/12 para `Kp > 1,0417`. O piso `ts ≈ 9,6 s` não depende da sintonia.
2. **Sintonias que buscam reduzir o erro saturam o atuador.** Qualquer `Kp > 36` viola o requisito f no modelo linear sem saturador (Lema sobre o salto inicial: `u(0⁺) = 25·Kp`).
3. **Rejeição da perturbação limitada ao mesmo fator `1/(1 + k·Kp)`** do seguimento da referência. Melhorar a rejeição implica piorar c (aumentar Kp).

**Conclusão de projeto (itens 18 e 24).** O compromisso recomendado é `Kp = 20 req/pp`. Entrega estabilidade robusta (±20% em todos os parâmetros da planta), `Mp = 2,52%`, `ts = 10,3 s`, folga de 400 req de atuação e MF ∞. **Não resolve o requisito d**, que é estruturalmente incompatível com c no modelo P puro; para atendê-lo são necessárias ação integral (PI, PID) ou saturador com Kp alto (contraexemplo do PD, `Kp = 650` com saturação, em `tests/test_pd.py::test_saturated_pd_can_have_sub_one_pp_error_with_large_gain`).

## Como reproduzir

```bash
.venv/bin/python -m controle_cpu.controllers.p_analise   # figuras, p_resultados.md e resultados/p.json
.venv/bin/python -m controle_cpu.comparacao              # tabela do item 25
.venv/bin/python -m controle_cpu.graficos_comparativos   # gráficos do item 26
.venv/bin/python -m pytest                               # testes
```

Código: [p.py](../../src/controle_cpu/controllers/p.py) (projeto e P discreto), [p_analise.py](../../src/controle_cpu/controllers/p_analise.py) (análises e figuras), [malha_fechada.py](../../src/controle_cpu/malha_fechada.py) e [metricas.py](../../src/controle_cpu/metricas.py) (comuns a todos os controladores).
