# Controlador PD — itens 16 a 24

Responsável: Integrante 4. Usa a planta de [modelagem.md](../modelagem.md):

```text
G(s) = Y(s)/U(s) = 0,04/[(2s+1)(3s+1)] = 0,04/(6s² + 5s + 1)   [pp/requisição]
```

A saída medida é `z = y + d`, com `d = 8·H(t−45)` pp aditiva na saída. O comando `u` é o incremento do limite de concorrência, com `L_s = 300 + u` e `0 ≤ u ≤ 900`. Os resultados da sintonia adotada e das tabelas desta seção vêm de `python -m controle_cpu.controllers.pd_analise`. As tabelas completas estão em [pd_resultados.md](pd_resultados.md) e as figuras, em [`figures/pd/`](../../figures/pd/).

**Resultado central:** o PD adotado atende a, b, c, e e f, mas **não atende o requisito d** (erro ≤ 1 pp). Os itens 16 e 24 demonstram a incompatibilidade entre esse erro e a exigência de manter o comando linear dentro dos limites, sem saturação. Essa conclusão não se estende automaticamente ao sistema com saturador. A CPU estabiliza em 48,1% (antes da perturbação), e não em 65%.

## 16. Requisitos e sua tradução para o plano s

O PD ideal `Kp(1 + Td·s)` é impróprio: não é implementável e seu ganho cresce sem limite com a frequência. Adota-se a derivada com filtro de primeira ordem, `Tf = Td/N`:

```text
C(s) = Kp [1 + Td·s/(Tf·s + 1)] = Kp [(Td + Tf)s + 1]/(Tf·s + 1),   C(∞) = Kp(1 + N)
[Kp] = req/pp,  [Td] = [Tf] = s,  N adimensional
```

| Requisito | Tradução usada no projeto |
|---|---|
| a. `tr` (10–90%) ≤ 8 s | `tr ≈ (1 − 0,4167ζ + 2,917ζ²)/ωₙ ≤ 8`, conferido por simulação |
| b. `ts` (2%) ≤ 18 s | `ts ≈ 4/σ ≤ 18` ⇒ parte real dos polos dominantes `σ ≥ 0,222 s⁻¹` |
| c. `Mp` ≤ 10% | `ζ ≥ 0,591` |
| d. Erro ≤ 1 pp | Malha tipo 0: `e∞ = 25/(1 + 0,04Kp) ≤ 1` ⇒ **`Kp ≥ 600 req/pp`** |
| e. MF ≥ 45° | Conferida no Bode (item 21) |
| f. 300 ≤ `L_s` ≤ 1.200 (comando linear sem saturação) | `u(0⁺) = 25·Kp(1 + N) ≤ 900` ⇒ `Kp(1 + N) ≤ 36`; e o salto da perturbação (item 22) |

**Incompatibilidade entre d e f no modelo linear sem saturação.** Sem integrador, `T(0) = 0,04Kp/(1 + 0,04Kp) < 1`. Para `e∞ ≤ 1 pp` seria preciso `Kp ≥ 600`, mas manter o comando linear inicial dentro da faixa exige `Kp(1 + N) ≤ 36`. Mesmo no caso limite de P puro (`Kp = 36`), o erro seria `25/2,44 = 10,2 pp`. Logo nenhum PD satisfaz simultaneamente d e essa condição de comando linear sem saturação. A sintonia adotada prioriza manter o comando nessa faixa.

**Cenário com saturador.** Limitar o comando aplicado a 900 requisições incrementais não limita Kp a 36: o comando desejado pode ultrapassar a faixa e ser recortado. Um contraexemplo reproduzível em `tests/test_pd.py` usa `Kp = 650`, `Td = 1,5 s`, `N = 1`, grade e atualização de `0,01 s`, saturação e arredondamento. O erro antes de 45 s é aproximadamente `0,92546 pp`, o erro em 90 s é `0,62998 pp`, e o limite aplicado fica entre 300 e 1.200. Esse caso refuta a impossibilidade geral de erro ≤ 1 pp com atuação saturada; não demonstra atendimento de todos os requisitos a–f e não substitui a sintonia adotada.

## 17. Funções de transferência

Com os ganhos adotados `Kp = 12`, `Td = 1,5 s`, `N = 1` (`Tf = 1,5 s`):

```text
C(s) = 12(3s + 1)/(1,5s + 1)
L(s) = C(s)G(s) = 0,48(3s + 1)/[(1,5s + 1)(2s + 1)(3s + 1)] = 0,48/[(1,5s + 1)(2s + 1)]
T(s) = Z(s)/R(s) = 0,48(3s + 1)/(9s³ + 13,5s² + 7,94s + 1,48) = 0,48/(3s² + 3,5s + 1,48)
S(s) = Z(s)/D(s) = (1,5s + 1)(6s² + 5s + 1)/(9s³ + 13,5s² + 7,94s + 1,48)
U(s) = C(s)S(s)[R(s) − D(s)]
```

Equação característica: **`9s³ + 13,5s² + 7,94s + 1,48 = 0`**. Em `T(s)`, o fator `(3s + 1)` cancela o polo `−1/3` e resta uma malha de 2ª ordem. O mesmo fator se cancela em `S(s)`, pois aparece também no numerador: `S(s) = (3s² + 3,5s + 1)/(3s² + 3,5s + 1,48)`. Portanto, com condições iniciais nulas, o polo −1/3 não aparece nas transferências da referência nem da perturbação para a saída medida. Ele continua na equação característica da realização completa. `T(0) = 0,324` e `S(0) = 0,676`.

## 18. Ganhos e justificativa matemática

### 18.1 Estabilidade (Routh-Hurwitz)

Primeira coluna: `9; 13,5; 6,953; 1,48`, todos positivos. A malha é estável. Com o zero cancelando `−1/τ₂`, a equação reduzida `2Tf·s² + (2 + Tf)s + (1 + 0,04Kp) = 0` tem todos os coeficientes positivos para qualquer `Kp > 0`: **o PD é estável para todo ganho**.

### 18.2 Cancelamento do polo lento e malha de 2ª ordem

Escolhe-se `Td + Tf = τ₂ = 3 s`, isto é, `Td = 3N/(N + 1)`. Resta `L(s) = 0,04Kp/[(2s + 1)(Tf·s + 1)]`, com

```text
ωₙ² = (1 + 0,04Kp)/(2Tf),     ζ = (2 + Tf)/(2·√(2Tf(1 + 0,04Kp)))
```

Para o adotado: `ωₙ = 0,7024 rad/s`, `ζ = 0,8305`, polos `−0,583 ± j0,391`. Como `T(s)` não tem zero, as fórmulas de 2ª ordem valem de fato: `Mp = 0,93%` (simulado: 0,92%), `tr ≈ 3,8 s` (3,68 s) e `ts ≈ 4/0,583 = 6,9 s` (5,71 s; a faixa de 2% é medida sobre o valor final).

**Fragilidade do cancelamento (parecer docente §3.1).** O polo cancelado é o **mais lento** da planta — essa é, em geral, a pior escolha do ponto de vista de robustez. Três consequências:

1. Qualquer desvio paramétrico (`τ₂` real ≠ 3 s) deixa um resíduo lento visível em respostas a perturbação e a condições iniciais não-nulas da planta.
2. O modo `−1/3` desaparece de `T(s)` e de `S(s)` para entrada em `R` e `D`, mas permanece **observável em respostas a condições iniciais internas**: se o estado da planta não está em zero, o modo lento reaparece na saída.
3. Textos clássicos (Ogata, Franklin et al.) recomendam cancelar o **polo rápido** ou usar ação derivativa sem cancelamento exato. Aqui o cancelamento foi aceito porque o modelo é didático e o projeto priorizou a redução direta da dinâmica da malha.

### 18.3 Escolha de N e Kp

O comando tem dois saltos instantâneos, ambos de tamanho `C(∞)` vezes o salto do erro:

- **t = 0** (referência, erro de 25 pp): `u(0⁺) = 25·Kp(1 + N) ≤ 900`.
- **t = 45 s** (perturbação, erro cai 8 pp): `u(45⁺) = 25Kp/(1 + 0,04Kp) − 8Kp(1 + N) ≥ 0`, que dá `Kp ≤ [25/(8(1 + N)) − 1]/0,04`.

A segunda condição domina. Para `N = 1`, `Kp ≤ 14,06`; para `N = 1,5`, `Kp ≤ 6,25`; para `N = 2`, `Kp ≤ 1,04`; e **para `N ≥ 2,125` nenhum `Kp > 0` mantém o comando linear na faixa sem saturação**. O erro `25/(1 + 0,04Kp)` diminui com `Kp`, então se escolhe `N = 1` e `Kp = 12`, com folga de 14,7% sobre o máximo. Resultado: `L_s ∈ [311; 900]`.

| Projeto | Kp | Td (s) | N | Erro (pp) | tr (s) | ts (s) | Mp (%) | L_s máx / mín | Atende? |
|---|---|---|---|---|---|---|---|---|---|
| **Adotado: cancela −1/τ₂, N = 1** | **12** | **1,5** | **1** | **16,89** | **3,68** | **5,71** | **0,92** | **900 / 311** | **só d falha** |
| Kp no limite (14,06) | 14,06 | 1,5 | 1 | 16,00 | 3,46 | 5,30 | 1,34 | 1003 / 300 | só d falha, sem folga |
| Cancela −1/τ₂, N = 2 | 11 | 2 | 2 | 17,36 | 3,31 | 5,34 | 0,26 | 1125 / 227 | d, f |
| Cancela −1/τ₂, N = 10 (valor usual) | 3 | 2,73 | 10 | 22,32 | 3,93 | 7,15 | 0,00 | 1125 / 103 | d, f |
| Cancela −1/τ₁, N = 1 | 12 | 1 | 1 | 16,89 | 4,43 | 7,48 | 0,01 | 900 / 311 | só d falha |
| Sem cancelamento (Td = 3 s, N = 10) | 3 | 3 | 10 | 22,32 | 3,40 | 5,78 | 0,29 | 1125 / 103 | d, f |
| Kp alto, N = 1 | 30 | 1,5 | 1 | 11,36 | 2,42 | 7,01 | 5,38 | 1800 / 161 | d, f |

Cancelar `−1/τ₁` deixa a resposta mais lenta (o polo lento fica ativo). Subir `Kp` reduz o erro, mas só com `L_s` fora da faixa. Usar `N = 10` (valor usual em PID) exigiria `Kp = 3` e deixaria o erro em 22 pp.

![Espaço de projeto](../../figures/pd/espaco_projeto_pd.png)

## 19. LGR do sistema compensado

Com `Td = 1,5 s` e `N = 1` fixos, varia-se `Kp` de 0 a ∞ em `1 + Kp·0,04(3s + 1)/[(1,5s + 1)(2s + 1)(3s + 1)] = 0`.

- Polos de malha aberta: `−2/3`, `−1/2`, `−1/3`. Zero: `−1/3`, que cancela o polo `−1/3` (esse ramo tem comprimento nulo).
- Os dois ramos restantes partem de `−2/3` e `−1/2`, encontram-se em `s = −0,583` (para `Kp ≈ 0,52`) e seguem pela **vertical `Re(s) = −0,583`**, que é também o centroide das assíntotas (±90°).
- Não há ramo no semiplano direito para nenhum `Kp > 0`, em concordância com o Routh.
- A parte real dos polos dominantes fica fixa em `−0,583`. Aumentar `Kp` só aumenta `ωₙ` e reduz `ζ`. Com `Kp = 12`, `ζ = 0,83`; `ζ = 0,591` só ocorreria com `Kp ≈ 48`, fora de f.

![LGR do PD](../../figures/pd/lgr_pd.png)

## 20. Resposta ao degrau de 25 pp (40% → 65%)

| Indicador | Linear | Restrito (Ts = 0,1 s, saturação, inteiro) | Requisito |
|---|---|---|---|
| Tempo de subida | 3,68 s | 3,66 s | ≤ 8 s |
| Tempo de acomodação (2%) | 5,71 s | 5,65 s | ≤ 18 s |
| Sobressinal | 0,92% | 1,03% | ≤ 10% |
| Erro em regime | **16,89 pp** | **16,88 pp** | **≤ 1 pp (não atende)** |

`tr`, `ts` e `Mp` seguem a convenção do grupo: são relativos ao **valor final da própria malha** (8,11 pp, isto é, CPU de 48,11%). Por isso parecem melhores que os do PI, mas a CPU nunca se aproxima dos 65% pedidos. O valor final vem de `T(0)·25 = 0,324 × 25`. O erro de 16,89 pp é `25/(1 + 0,04Kp)`.

![Resposta do PD](../../figures/pd/resposta_pd.png)

## 21. Bode e margens

```text
∠L(jω) = −arctan(2ω) − arctan(1,5ω)      (o zero e o polo em −1/3 se cancelam)
|L(0)| = 0,04Kp = 0,48  (−6,4 dB)
```

O módulo é máximo em `ω = 0` e vale `0,48 < 1`: **não há cruzamento de 0 dB**, e a margem de fase clássica **não está definida** (não existe ωc). A robustez em módulo é dada pela **margem de módulo** `1 − ‖L‖∞ = 1 − 0,48 = 0,52`, equivalente a `20·log₁₀(1/0,48) ≈ 1,60 dB` de folga antes do primeiro cruzamento de 0 dB (requisito e atendido, pois não há cruzamento). A fase só tende a −180° quando `ω → ∞`, então **MG = ∞**. O cruzamento de ganho só existiria com `Kp > 25`, fora de f. A baixa frequência é plana, com ganho DC finito: é a assinatura do erro de regime não nulo. Na tabela do item 25, consta "sem cruzamento de 0 dB" em vez de um valor numérico de MF.

![Bode do PD](../../figures/pd/bode_pd.png)

## 22. Esforço de controle, saturação, arredondamento e filtragem derivativa

**Limite solicitado no modelo linear.** `u(0⁺) = 25·24 = 600` (`L_s = 900`), decaindo a `L_s ≈ 503`. Em `t = 45 s`, o comando cai `8·24 = 192` de imediato, a `L_s = 311`, e converge a `L_s ≈ 438`. Logo `L_s ∈ [311; 900] ⊂ [300; 1.200]`: **o PD adotado não satura**. A margem inferior é pequena (11 req.).

**Filtragem derivativa.** O filtro `Tf = Td/N` tem duas funções: torna `C(s)` própria e limita `C(∞) = Kp(1 + N)`. Quanto maior `N`, maior o salto do comando e o ganho de ruído. Com `Kp = 12` e zero fixo em −1/3:

| N | Tf (s) | C(∞) | L_s máx lin. | L_s mín lin. | ts (s) | σ do comando c/ ruído (req.) | Tempo saturado (%) |
|---|---|---|---|---|---|---|---|
| **1** | 1,5 | 24 | 900 | 311 | 5,71 | 4,6 | 0,0 |
| 2 | 1,0 | 36 | 1200 | 215 | 5,12 | 6,7 | 0,6 |
| 5 | 0,5 | 72 | 2100 | −73 | 5,05 | 12,5 | 1,2 |
| 10 | 0,27 | 132 | 3600 | −553 | 5,18 | 20,7 | 1,1 |
| 20 | 0,14 | 252 | 6600 | −1513 | 5,24 | 33,2 | 1,0 |
| 50 | 0,06 | 612 | 15600 | −4393 | 5,27 | 54,6 | 0,7 |

O ruído é branco, gaussiano, de σ = 0,2 pp na medição. É **hipotético**: o modelo base não tem ruído. A coluna mostra a tendência: o ruído no comando cresce quase proporcionalmente a `C(∞)`. A melhora de `ts` com `N` é pequena (5,71 → 5,05 s) e termina em `N ≈ 5`. O tempo saturado não cresce sempre, porque o pulso fica mais curto, mas sua amplitude sobe. O PD ideal (`N → ∞`) daria, em Ts = 0,1 s, um salto de `Kp·Td/Ts·25 ≈ 4.500 req`.

![Filtro derivativo](../../figures/pd/filtro_derivativo_pd.png)

**Implementação restrita.** Em cada período `Ts = 0,1 s`: `e = 25 − z`; `D = (Tf·D⁻ + Kd(e − e⁻))/(Tf + Ts)` (Euler regressivo); `v = Kp·e + D`; `L = 300 + v`; satura em [300, 1.200]; arredonda para inteiro. Não há integrador, portanto **não há windup** e nenhum anti-windup é necessário.

**Arredondamento.** Uma requisição vale 0,04 pp. O desvio máximo da CPU entre o modelo com e sem arredondamento é de **0,012 pp**. Não há ciclo-limite. A diferença máxima entre restrito e linear é de 0,030 pp.

**Período de atualização.**

| Ts | 0,1 s | 0,5 s | 1,0 s | 2,0 s |
|---|---|---|---|---|
| Mp (%) | 1,18 | 2,36 | 4,16 | 8,56 |
| ts (s) | 5,61 | 8,42 | 9,58 | 10,63 |

Recomenda-se `Ts ≤ 1 s`. Com `Ts = 2 s` o sobressinal já se aproxima de 10%. O Euler regressivo mantém a estabilidade em todos os casos.

## 23. Rejeição da perturbação de +8 pp

```text
Z(s)/D(s) = S(s) = (1,5s + 1)(6s² + 5s + 1)/(9s³ + 13,5s² + 7,94s + 1,48)
```

- **S(0) = 1/(1 + 0,04Kp) = 0,676**: a perturbação não é eliminada. Em regime, a CPU sobe `8 × 0,676 = 5,41 pp`, de 48,11% a **53,51%**. Em malha aberta subiria 8 pp.
- **S(∞) = 1**: em `t = 45 s` a CPU salta 8 pp (para 56,1%), como em qualquer controlador causal. O pico se atenua em cerca de 3 s.
- A CPU **nunca volta** à faixa 65 ± 0,5%: o erro final em 90 s é de 11,49 pp. Na tabela do item 25, o "pico após 45 s" do PD (−11,51) é o desvio em relação a 65% (a CPU fica abaixo da referência), e a recuperação é "não retorna".
- Curiosamente, o erro absoluto em relação a 65% **diminui** após 45 s (de 16,9 para 11,5 pp), porque a perturbação soma 5,4 pp à CPU. Isso não é mérito do controle.

![Perturbação](../../figures/pd/perturbacao_pd.png)

## 24. Limitações do PD

1. **Erro de regime no modelo linear (tipo 0).** `e∞ = 25/(1 + 0,04Kp)` é não nulo para ganho finito. Atingir erro ≤ 1 pp exige `Kp ≥ 600`, incompatível com `Kp(1 + N) ≤ 36` para manter o comando linear inicial na faixa. Isso não prova impossibilidade no cenário saturado, como mostra o contraexemplo do item 16. A ação integral permite eliminar o erro constante em malha estável quando o equilíbrio é viável; o PD adotado mantém erro de 16,9 pp.
2. **A perturbação só é atenuada** por `1/(1 + 0,04Kp)` (32% a menos). Nunca é rejeitada.
3. **A derivada compete com a faixa de atuação.** O salto `8·Kp(1 + N)` gerado pela perturbação exige `N < 2,125` para algum `Kp > 0` manter o comando linear não negativo após a perturbação em regime. Isso dá ao PD adotado apenas um avanço de fase leve (`N = 1`). Com `N` maior, o comando sai da faixa e satura em 300.
4. **Sem cruzamento de 0 dB.** A MF clássica não está definida; a robustez em módulo é `1,60 dB` (= `20·log₁₀(1/0,48)`). O resultado é favorável a estabilidade (MG = ∞), mas reflete ganho de malha baixo (`0,48`), não uma folga projetada por margem de fase.
5. **Dependência do modelo.** Com ±20% em `k`, `τ₁` e `τ₂`, os requisitos a, b, c continuam atendidos (pior `ts = 7,7 s` com τ₂ −20%, `Mp ≤ 2,6%`), porque a malha é bem amortecida e o cancelamento não é crítico. Com `k +20%`, porém, `L_s` mínimo cai a 298 req., abaixo de 300 (a saturação absorve isso). O erro de regime varia de 15,9 a 18,1 pp.
6. **Implementação discreta.** Exige `Ts ≤ 1 s`.

**Conclusão.** O PD adotado apresenta erro de regime de 16,9 pp e não cumpre o requisito d. PI e PID atendem a todos os requisitos (ver a [tabela comparativa](../tabela_comparativa.md)). Outras sintonias de PD com saturação exigem análise própria de estabilidade, desempenho e esforço, sem aplicar a elas a restrição deduzida para o comando linear sem saturação.

## Como reproduzir

```bash
.venv/bin/python -m controle_cpu.controllers.pd_analise   # figuras, pd_resultados.md e resultados/pd.json
.venv/bin/python -m controle_cpu.comparacao               # tabela do item 25
.venv/bin/python -m controle_cpu.graficos_comparativos    # gráficos do item 26
.venv/bin/python -m pytest                                # testes
```

Código: [pd.py](../../src/controle_cpu/controllers/pd.py) (projeto e PD discreto), [pd_analise.py](../../src/controle_cpu/controllers/pd_analise.py) (análises e figuras), [graficos_comparativos.py](../../src/controle_cpu/graficos_comparativos.py) (item 26).
