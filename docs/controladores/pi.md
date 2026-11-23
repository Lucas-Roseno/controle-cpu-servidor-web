# Controlador PI — itens 16 a 24

Responsável: Integrante 3. Usa a planta de [modelagem.md](../modelagem.md):

```text
G(s) = Y(s)/U(s) = 0,04/[(2s+1)(3s+1)] = 0,04/(6s² + 5s + 1)   [pp/requisição]
```

A saída medida é `z = y + d`. A perturbação `d = 8·H(t−45)` pp é aditiva na saída. O comando `u` é o incremento do limite de concorrência, com `L_s = 300 + u` e `0 ≤ u ≤ 900`. Todos os números desta seção vêm de `python -m controle_cpu.controllers.pi_analise`. As tabelas completas estão em [pi_resultados.md](pi_resultados.md) e as figuras, em [`figures/pi/`](../../figures/pi/).

## 16. Requisitos e sua tradução para o plano s

| Requisito | Tradução usada no projeto |
|---|---|
| a. `tr` (10–90%) ≤ 8 s | Para ζ = 0,7: `tr ≈ (1 − 0,4167ζ + 2,917ζ²)/ωₙ ≤ 8` ⇒ `ωₙ ≥ 0,27 rad/s` |
| b. `ts` (2%) ≤ 18 s | `ts ≈ 4/σ ≤ 18` ⇒ parte real dos polos dominantes `σ ≥ 4/18 ≈ 0,222 s⁻¹` |
| c. `Mp` ≤ 10% | `ζ ≥ −ln(0,10)/√(π² + ln²0,10) = 0,591` |
| d. Erro ≤ 1 pp | A integral torna a malha tipo 1: `e∞ = 0` para degrau de referência **e** de perturbação na saída |
| e. MF ≥ 45° | Conferida no Bode (item 21) |
| f. 300 ≤ `L_s` ≤ 1.200 | `0 ≤ u ≤ 900`. Pelo teorema do valor inicial, `u(0⁺) = 25·Kp`, o que já exige `Kp ≤ 36 req/pp` |

As fórmulas de segunda ordem são o ponto de partida. A malha com PI tem três polos e um zero, por isso todos os valores finais foram **conferidos por simulação**.

## 17. Funções de transferência

Controlador, com unidades `[Kp] = req/pp` e `[Ki] = req/(pp·s)`:

```text
C(s) = Kp + Ki/s = (Kp·s + Ki)/s = Kp(Ti·s + 1)/(Ti·s),    Ti = Kp/Ki
```

Malha aberta compensada, adimensional (pp/pp):

```text
L(s) = C(s)G(s) = 0,04(Kp·s + Ki) / [s(6s² + 5s + 1)]
```

Malha fechada, com realimentação unitária negativa:

```text
T(s) = Z(s)/R(s) = 0,04(Kp·s + Ki) / [6s³ + 5s² + (1 + 0,04Kp)s + 0,04Ki]
S(s) = Z(s)/D(s) = s(6s² + 5s + 1) / [6s³ + 5s² + (1 + 0,04Kp)s + 0,04Ki]
U(s) = C(s)S(s)[R(s) − D(s)]
```

Com os ganhos adotados, `Kp = 22` e `Ki = 6,6`:

```text
C(s) = 22 + 6,6/s = (22s + 6,6)/s
T(s) = (0,88s + 0,264)/(6s³ + 5s² + 1,88s + 0,264)
S(s) = (6s³ + 5s² + s)/(6s³ + 5s² + 1,88s + 0,264)
U(s)/R(s) = (22s + 6,6)(6s² + 5s + 1)/(6s³ + 5s² + 1,88s + 0,264)
```

Equação característica: **`6s³ + 5s² + 1,88s + 0,264 = 0`**.

## 18. Ganhos e justificativa matemática

### 18.1 Estabilidade (Routh-Hurwitz) para o PI genérico

| Linha | Coluna 1 | Coluna 2 |
|---|---|---|
| s³ | 6 | 1 + 0,04Kp |
| s² | 5 | 0,04Ki |
| s¹ | 1 + 0,04Kp − 0,048Ki | 0 |
| s⁰ | 0,04Ki | |

Estabilidade assintótica ⇔ **`Ki > 0` e `Ki < (1 + 0,04Kp)/0,048 = 20,83 + 0,833Kp`**. A condição implica `Kp > −25`. Para `Kp = 22`, o limite é `Ki < 39,17`. O valor adotado `Ki = 6,6` fica cerca de 5,9 vezes abaixo dele. Primeira coluna: `6; 5; 1,5632; 0,264`, todos positivos.

### 18.2 Limite estrutural: a soma dos polos é fixa

Normalizando a equação característica, `s³ + (5/6)s² + …`, o coeficiente de `s²` **não depende de Kp nem de Ki**. Pelas relações de Girard:

```text
p₁ + p₂ + p₃ = −5/6 s⁻¹   (para quaisquer ganhos do PI)
```

O PI apenas redistribui essa soma. Considere um par dominante `−σ ± jωd` e um polo real `−p₃`, com `p₃ = 5/6 − 2σ`. A taxa de decaimento do modo mais lento vale `min(σ, 5/6 − 2σ)`. Essa função atinge o máximo quando as partes reais são iguais:

```text
σ = 5/6 − 2σ  ⇒  σ* = 5/18 ≈ 0,2778 s⁻¹  ⇒  ts ≈ 4/σ* ≈ 14,4 s
```

Logo, **nenhum PI faz o modo mais lento decair mais rápido que e^(−5t/18)**. O requisito de 18 s cabe nesse limite, com folga pequena. Pedir `ts` menor que cerca de 14 s exigiria mexer no coeficiente de `s²`, o que só a ação derivativa faz (PD/PID).

### 18.3 Alocação de polos

Polinômio desejado, com par `(ζ, ωₙ = σ/ζ)` e polo real em `−p₃`:

```text
(s + p₃)(s² + 2σs + ωₙ²) = s³ + (2σ + p₃)s² + (ωₙ² + 2σp₃)s + ωₙ²p₃
```

Igualando com `s³ + (5/6)s² + [(1 + 0,04Kp)/6]s + 0,04Ki/6`:

```text
Kp = [6(ωₙ² + 2σp₃) − 1]/0,04        Ki = 6ωₙ²p₃/0,04
```

Escolhas: `σ = 5/18`, que é o ótimo do item 18.2, e **`ζ = 0,7`**. Esse ζ deixa folga sobre `ζ ≥ 0,591`, porque o zero do PI aumenta o sobressinal em relação à fórmula de segunda ordem. Resultam `ωₙ = 0,3968 rad/s` e `ωd = 0,2834 rad/s`. Os ganhos exatos são `Kp = 21,77 req/pp` e `Ki = 6,561 req/(pp·s)`. Para facilitar a implementação, adotam-se **`Kp = 22 req/pp` e `Ki = 6,6 req/(pp·s)` (`Ti = 3,33 s`)**. Com eles, os polos ficam em `−0,2788 ± j0,2861` e `−0,2757` s⁻¹, praticamente sobre o projeto.

A família inclui o projeto clássico por cancelamento: `σ = 1/4` gera `Ti = 3 s`, cujo zero cancela o polo lento `−1/3`. As alternativas foram comparadas no modelo linear:

| Projeto | Kp | Ki | tr (s) | ts (s) | Mp (%) | MF (°) | L_s máx | Atende? |
|---|---|---|---|---|---|---|---|---|
| Ti = τ₁ = 2 s (cancela −1/2) | 8,50 | 4,25 | 8,93 | 25,11 | 4,60 | 65,2 | 978 | **não** (a, b) |
| Ti = τ₂ = 3 s (cancela −1/3) | 19,13 | 6,38 | 5,95 | 16,74 | 4,60 | 65,2 | 1048 | sim |
| σ = 5/18, ζ = 0,6 | 30,30 | 8,93 | 4,19 | 12,68 | 7,83 | 60,9 | 1252 | **não** (f) |
| σ = 5/18, ζ = 0,8 | 16,23 | 5,02 | 7,65 | 11,89 | 0,81 | 70,9 | 966 | sim |
| **Adotado (σ = 5/18, ζ ≈ 0,7)** | **22** | **6,6** | **5,66** | **14,41** | **3,30** | **66,7** | **1069** | **sim** |

Por que não as alternativas:

- **Cancelar o polo rápido** (`Ti = 2 s`) deixa `σ = 1/6` e `ts ≈ 24 s`. É inviável, como prevê o item 18.2.
- **Cancelar o polo lento** atende os requisitos nominais. Porém `σ = 0,25 < 5/18` deixa `ts = 16,7 s`, perto do limite. Com τ₂ 20% maior, o `ts` chega a **19,4 s e viola o requisito**; o projeto adotado fica em 17,8 s (tabela de robustez em [pi_resultados.md](pi_resultados.md)). O cancelamento depende de conhecer τ₂ com exatidão, e o enunciado admite que os parâmetros são hipotéticos.
- **ζ = 0,6** acelera a resposta, mas pede `L_s = 1.252 > 1.200` e passaria a depender de saturação.
- **ζ = 0,8** deixa o `tr` em 7,65 s, quase no limite de 8 s. O `ts` de 11,9 s só ocorre porque o sobressinal (0,8%) fica abaixo da faixa de 2%. É um valor frágil: pequenas variações devolvem `ts` próximo de 14 s (ver os saltos em [espaco_projeto_pi.png](../../figures/pi/espaco_projeto_pi.png)).

![Espaço de projeto](../../figures/pi/espaco_projeto_pi.png)

## 19. LGR do sistema compensado

Com `Ti = 10/3 s` fixo, varia-se `Kp` de 0 a ∞ em

```text
1 + Kp · 0,04(s + 0,3)/[s(6s² + 5s + 1)] = 0
```

- Polos de malha aberta: `0`, `−1/3`, `−1/2`. Zero: `−Ki/Kp = −0,3`.
- Eixo real: o LGR ocupa `[−0,3; 0]` (ramo de 0 até o zero) e `[−0,5; −1/3]`.
- Dois ramos (`n − m = 2`) partem de `−1/3` e `−1/2`, encontram-se em `s ≈ −0,390` (para `Kp ≈ 4,05`) e seguem para assíntotas a ±90°. O centroide fica em `(0 − 1/3 − 1/2 + 0,3)/2 = −0,267`.
- Todos os ramos permanecem no semiplano esquerdo para qualquer `Kp > 0`. Isso confirma o Routh: com `1/Ti = 0,3 < 0,833`, a condição `Ki < 20,83 + 0,833Kp` vale sempre. Daí `MG = ∞`.
- Aumentar `Kp` com `Ti` fixo **não acelera** a resposta: a parte real do par tende a −0,267, e só o amortecimento cai. É outra forma de enxergar o limite estrutural do item 18.2.
- Polos adotados (Kp = 22): **`−0,279 ± j0,286` e `−0,276` s⁻¹**, dentro da região desejada (ζ ≥ 0,59 e σ ≥ 0,222).

![LGR do PI](../../figures/pi/lgr_pi.png)

## 20. Resposta ao degrau de 25 pp (40% → 65%)

| Indicador | Linear | Restrito (Ts = 0,1 s, saturação, inteiro) | Requisito |
|---|---|---|---|
| Tempo de subida | 5,66 s | 5,60 s | ≤ 8 s |
| Tempo de acomodação (2%) | 14,41 s | 14,90 s | ≤ 18 s |
| Sobressinal | 3,30% | 3,92% | ≤ 10% |
| Erro em regime | 0 pp | 0 pp | ≤ 1 pp |

Na escala absoluta, a CPU parte de 40%, cruza 42,5% e 62,5% (10% e 90% da variação), atinge o pico de **65,82% em t ≈ 11,6 s** e permanece na faixa **64,5–65,5%** a partir de 14,4 s. O valor final é exatamente 65%, pois `T(0) = 1`.

![Resposta do PI](../../figures/pi/resposta_pi.png)

## 21. Bode e margens

```text
∠L(jω) = −90° + arctan(ω/0,3) − arctan(2ω) − arctan(3ω)
```

Como `arctan(ω/0,3) > arctan(3ω)` para todo `ω > 0`, vale `∠L > −90° − arctan(2ω) > −180°`. A fase **nunca cruza −180°**, então **MG = ∞**. O módulo cruza 0 dB em **ωc = 0,246 rad/s**, onde a fase é −113,3°: **MF = 66,7°**, acima de 45°. A inclinação de −20 dB/década em baixa frequência (integrador) mostra o ganho DC infinito que zera o erro estacionário. Em alta frequência, a inclinação de −40 dB/década atenua ruídos de medição.

![Bode do PI](../../figures/pi/bode_pi.png)

## 22. Esforço de controle, saturação, arredondamento e windup

**Limite solicitado no modelo linear.** O comando tem quatro momentos:

- Em `t = 0⁺`, `u = Kp·25 = 550` (`L_s = 850`).
- Atinge o pico de **769 em t = 3,3 s** (`L_s = 1.069`) e converge para 625 (`L_s = 925`).
- Em `t = 45 s`, cai instantaneamente `Kp·8 = 176` (`L_s = 749`) e chega ao mínimo de **379** (`L_s = 679`).
- Termina em `425 = 17/0,04` (`L_s = 725`).

Assim, **`L_s ∈ [679; 1.069]` ⊂ [300; 1.200]**: o PI adotado **não satura**, e o modelo restrito acompanha o linear. A diferença máxima entre os dois é de 0,17 pp e vem do período de amostragem, não da saturação.

**Implementação restrita.** Em cada período `Ts = 0,1 s`, o controlador executa:

1. `e = 25 − z`;
2. `v = Kp·e + Ki·ξ`;
3. `L = 300 + v`;
4. satura `L` em [300, 1.200];
5. arredonda `L` para inteiro;
6. integra `ξ` com **integração condicional**: congela a integral se o comando está saturado e o erro empurra para mais saturação.

**Arredondamento.** Uma requisição equivale a 0,04 pp, 25 vezes menos que a tolerância de 1 pp. Os valores de regime, 625 e 425, já são inteiros, portanto não há ciclo-limite. Em relação ao mesmo PI sem arredondamento, o desvio máximo é de **0,008 pp**.

**Período de atualização.** O desempenho degrada com Ts:

| Ts | 0,1 s | 0,5 s | 1,0 s | 2,0 s |
|---|---|---|---|---|
| Mp (%) | 3,92 | 6,74 | **10,92** | **20,96** |
| ts (s) | 14,90 | 16,22 | 17,19 | **27,64** |

Recomenda-se **Ts ≤ 0,5 s**, isto é, `ωc·Ts ≤ 0,12`.

**Windup.** O PI adotado não satura, então o windup não aparece no cenário nominal. Para avaliar o fenômeno, simulou-se um PI deliberadamente agressivo (`Kp = 55`, `Ki = 16`, ζ ≈ 0,45), cujo comando inicial `L_s = 300 + 55·25 = 1.675` excede 1.200:

| Cenário (PI agressivo) | Mp (%) | ts (s) | L_s desejado máx. |
|---|---|---|---|
| Linear, sem saturação | 19,21 | 13,62 | 1.849 |
| Saturado, **sem anti-windup** | **27,15** | 15,46 | 2.007 |
| Saturado + integração condicional | 0,00 | 14,52 | 1.675 |
| Saturado + retrocálculo (Tt = Ti) | 9,51 | 14,67 | 1.780 |

Sem anti-windup, a integral continua acumulando enquanto `L_s` está preso em 1.200. O comando desejado chega a 2.007, e a CPU ultrapassa a referência (27% de sobressinal) até descarregar esse excesso. A integração condicional elimina o efeito. Por isso o PI implementado a mantém ativa, mesmo sem saturar no cenário nominal. A proteção também cobre o limite inferior: o mínimo do comando cai cerca de 30,75 requisições por pp de perturbação, então uma perturbação acima de **≈ 20 pp** levaria `L_s` a 300.

![Windup](../../figures/pi/windup_pi.png)

## 23. Rejeição da perturbação de +8 pp

```text
Z(s)/D(s) = S(s) = (6s³ + 5s² + s)/(6s³ + 5s² + 1,88s + 0,264)
```

- **S(0) = 0**: o fator `s` no numerador, vindo do integrador, anula o erro estacionário. O limite volta a `L_s = 725`, e a CPU retorna a 65%.
- **S(∞) = 1**: no instante `t = 45 s`, a CPU salta para **73%** (desvio de 8 pp). Como `G` é estritamente própria, **nenhum controlador causal** reduz esse pico instantâneo de uma perturbação aditiva na saída. A diferença entre controladores está na recuperação.
- O PI volta à faixa 65 ± 0,5% em **7,5 s** (t ≈ 52,5 s). O subsinal mínimo é de 64,74% em t ≈ 56,6 s, e o erro em t = 90 s é nulo. A integral do erro absoluto após 45 s vale 33,1 pp·s.
- Em malha aberta, com `u = 625` fixo, a CPU permaneceria em 73%. Um controlador sem integral com o mesmo `Kp = 22` deixaria `8/(1 + 0,88) = 4,26 pp` de erro permanente, porque nele `S(0) = 1/(1 + 0,04Kp)`.

![Perturbação](../../figures/pi/perturbacao_pi.png)

## 24. Limitações do PI

O PI adotado **atende a todos os requisitos a–f**, no modelo linear e com restrições. As limitações demonstradas são:

1. **Rapidez limitada estruturalmente.** A soma dos polos é `−5/6` para quaisquer ganhos (item 18.2). Portanto `ts ≈ 14 s` é praticamente o mínimo alcançável com PI. Requisitos mais rápidos exigiriam ação derivativa, que altera o coeficiente de `s²`. Aumentar `Kp` com `Ti` fixo só reduz o amortecimento, pois a assíntota permanece em −0,267.
2. **Sintonias mais agressivas violam a restrição de atuação.** Para ζ ≤ 0,6, o limite solicitado excede 1.200. Sem anti-windup, a saturação piora o sobressinal (27% contra 19% no modelo linear).
3. **O pico da perturbação na saída é inevitável** (S(∞) = 1). O controlador só atua sobre a recuperação.
4. **Dependência do modelo.** O projeto adotado tolera ±20% em `k`, `τ₁` e `τ₂`: o pior caso tem `ts = 17,8 s`, `Mp = 6,4%` e `MF ≥ 62,9°`. O projeto por cancelamento falha nesse teste. Ainda assim, o modelo é local e hipotético, e uma implantação real exigiria identificação experimental.
5. **Implementação discreta.** Exige `Ts ≤ 0,5 s`. Com `Ts = 1 s`, o sobressinal já viola o requisito c.

## Como reproduzir

```bash
.venv/bin/python -m controle_cpu.controllers.pi_analise   # figuras, pi_resultados.md e resultados/pi.json
.venv/bin/python -m controle_cpu.comparacao               # tabela do item 25
.venv/bin/python -m pytest                                # testes
```

Código: [pi.py](../../src/controle_cpu/controllers/pi.py) (projeto e PI discreto), [pi_analise.py](../../src/controle_cpu/controllers/pi_analise.py) (análises e figuras), [malha_fechada.py](../../src/controle_cpu/malha_fechada.py) e [metricas.py](../../src/controle_cpu/metricas.py) (comuns a todos os controladores).
