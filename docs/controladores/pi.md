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
| b. `ts` (2%) ≤ 18 s | Estimativa inicial `ts ≈ 4/σ ≤ 18` ⇒ `σ ≥ 4/18 ≈ 0,222 s⁻¹`, conferida por simulação (item 18.2) |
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

Com os ganhos adotados, `Kp = 24` e `Ki = 6,4` (`Ti = 3,75 s`):

```text
C(s) = 24 + 6,4/s = (24s + 6,4)/s
T(s) = (0,96s + 0,256)/(6s³ + 5s² + 1,96s + 0,256)
S(s) = (6s³ + 5s² + s)/(6s³ + 5s² + 1,96s + 0,256)
U(s)/R(s) = (24s + 6,4)(6s² + 5s + 1)/(6s³ + 5s² + 1,96s + 0,256)
```

Equação característica: **`6s³ + 5s² + 1,96s + 0,256 = 0`**.

## 18. Ganhos e justificativa matemática

### 18.1 Estabilidade (Routh-Hurwitz) para o PI genérico

| Linha | Coluna 1 | Coluna 2 |
|---|---|---|
| s³ | 6 | 1 + 0,04Kp |
| s² | 5 | 0,04Ki |
| s¹ | 1 + 0,04Kp − 0,048Ki | 0 |
| s⁰ | 0,04Ki | |

Estabilidade assintótica ⇔ **`Ki > 0` e `Ki < (1 + 0,04Kp)/0,048 = 20,83 + 0,833Kp`**. A condição implica `Kp > −25`. Para `Kp = 24`, o limite é `Ki < 40,83`. O valor adotado `Ki = 6,4` fica cerca de 6,4 vezes abaixo dele. Primeira coluna: `6; 5; 1,6528; 0,256`, todos positivos.

### 18.2 A soma dos polos é fixa — o que isso limita e o que não limita

Normalizando a equação característica, `s³ + (5/6)s² + …`, o coeficiente de `s²` **não depende de Kp nem de Ki**. Pelas relações de Girard:

```text
p₁ + p₂ + p₃ = −5/6 s⁻¹   (para quaisquer ganhos do PI)
```

Com um par `−σ ± jωd` e um polo real `−p₃`, vale `p₃ = 5/6 − 2σ`. É preciso separar duas afirmações (parecer docente §3.3):

- **Limite estrutural (fato):** a soma `p₁ + p₂ + p₃ = −5/6` é fixa pela planta e pela estrutura PI, independentemente dos ganhos. Esse é um invariante.
- **Escolha ótima (consequência):** se, **adicionalmente**, forem impostas partes reais iguais aos três polos, então a parte real comum vale `σ* = 5/18 ≈ 0,278 s⁻¹`, que maximiza `min(σ, 5/6 − 2σ)`. Isso é um ponto ótimo sob a função custo "maximizar a parte real do polo mais lento", não um limite geral: alocações com partes reais diferentes são perfeitamente permitidas.

Em qualquer caso, **nenhum PI faz todos os modos decaírem mais rápido que `e^(−5t/18)`**, porque pelo menos um polo tem parte real `≤ 5/18`.

Esse limite **não** se traduz em `ts ≥ 4/σ* ≈ 14,4 s`. A estimativa `ts ≈ 4/σ` trata o envelope de cada modo isoladamente. A acomodação de 2% depende também dos **resíduos** de cada modo e de como eles se combinam. Se o par for mais rápido (`σ > 5/18`), o polo real fica mais lento, mas sua parcela na resposta tem sinal oposto ao sobressinal do par. A cauda lenta então compensa o pico e a saída entra cedo na faixa de 2%. A simulação confirma: o projeto adotado tem polo real em `−0,225 s⁻¹` (mais lento que 5/18) e acomoda em **8,76 s**, contra 14,53 s do projeto com partes reais iguais.

### 18.3 Alocação de polos

Polinômio desejado, com par `(ζ, ωₙ = σ/ζ)` e polo real em `−p₃ = −(5/6 − 2σ)`:

```text
(s + p₃)(s² + 2σs + ωₙ²) = s³ + (2σ + p₃)s² + (ωₙ² + 2σp₃)s + ωₙ²p₃
```

Igualando com `s³ + (5/6)s² + [(1 + 0,04Kp)/6]s + 0,04Ki/6`:

```text
Kp = [6(ωₙ² + 2σp₃) − 1]/0,04        Ki = 6ωₙ²p₃/0,04
```

Escolhas: **`σ = 0,30 s⁻¹`** para o par (acima de 5/18, pelo argumento do item 18.2) e **`ζ = 0,7`**. Esse ζ deixa folga sobre `ζ ≥ 0,591`, **porque a fórmula clássica de 2ª ordem (`Mp = exp(−πζ/√(1−ζ²))`) ignora o zero do PI em `−Ki/Kp ≈ −0,267`, que está na mesma ordem de grandeza dos polos dominantes (parecer docente §3.2).** Zeros reais negativos próximos dos polos aumentam o sobressinal real em 30–50% em relação ao previsto. Uma estimativa corrigida é

```text
Mp_corr ≈ Mp₀·(1 + β²/α²),   β = parte imaginária do polo, α = |zero + σ|
```

(válida para zero real negativo entre os polos e o eixo imaginário). Com os valores adotados, `α ≈ 0,037`, `β ≈ 0,312`, o fator de correção é grande, e por isso o relatório afere `Mp` por **simulação**, não pela fórmula. Resultam `ωₙ = 0,4286 rad/s`, `ωd = 0,3061 rad/s` e `p₃ = 5/6 − 0,6 = 0,2333 s⁻¹`. Os ganhos exatos são `Kp = 23,55 req/pp` e `Ki = 6,429 req/(pp·s)`. Para facilitar a implementação, adotam-se **`Kp = 24 req/pp` e `Ki = 6,4 req/(pp·s)` (`Ti = 3,75 s`)**. Com eles, os polos ficam em `−0,3043 ± j0,3119` e `−0,2246` s⁻¹, praticamente sobre o projeto.

A família também contém os projetos clássicos por cancelamento: `σ = 1/4` gera `Ti = 3 s`, cujo zero cancela o polo lento `−1/3`, e `σ = 1/6` gera `Ti = 2 s`. As alternativas foram comparadas no modelo linear:

| Projeto | Kp | Ki | tr (s) | ts (s) | Mp (%) | MF (°) | L_s máx | Atende? |
|---|---|---|---|---|---|---|---|---|
| Ti = τ₁ = 2 s (cancela −1/2) | 8,50 | 4,25 | 8,93 | 25,11 | 4,60 | 65,2 | 978 | **não** (a, b) |
| Ti = τ₂ = 3 s (cancela −1/3) | 19,13 | 6,38 | 5,95 | 16,74 | 4,60 | 65,2 | 1048 | sim |
| σ = 5/18 (partes reais iguais), ζ = 0,7 | 21,77 | 6,56 | 5,70 | 14,53 | 3,29 | 66,7 | 1065 | sim |
| σ = 0,30, ζ = 0,6 | 33,50 | 8,75 | 4,11 | 11,15 | 5,56 | 63,2 | 1289 | **não** (f) |
| σ = 0,30, ζ = 0,8 | 17,09 | 4,92 | 7,85 | 12,83 | 0,00 | 72,8 | 956 | sim |
| **Adotado (σ = 0,30, ζ ≈ 0,7)** | **24** | **6,4** | **5,72** | **8,76** | **0,93** | **69,6** | **1073** | **sim** |

Por que não as alternativas:

- **Cancelar o polo rápido** (`Ti = 2 s`) deixa `σ = 1/6` e `ts ≈ 25 s`, violando b.
- **Cancelar o polo lento** atende os requisitos nominais, mas `ts = 16,7 s` fica perto do limite. Com τ₂ 20% maior chega a **19,4 s** e viola b. O projeto adotado fica em 15,8 s nesse caso.
- **Partes reais iguais** (`σ = 5/18`) maximiza a taxa do modo mais lento, mas acomoda em 14,5 s: o polo real e o par têm a mesma velocidade e as parcelas não se compensam. No pior caso de ±20% simultâneos, chega a 21,6 s; o adotado, a 19,7 s.
- **ζ = 0,6** acelera a resposta, mas pede `L_s = 1.289 > 1.200` e passaria a depender de saturação.
- **ζ = 0,8** deixa o `tr` em 7,85 s, quase no limite de 8 s.

![Espaço de projeto](../../figures/pi/espaco_projeto_pi.png)

## 19. LGR do sistema compensado

Com `Ti = 3,75 s` fixo, varia-se `Kp` de 0 a ∞ em

```text
1 + Kp · 0,04(s + 0,2667)/[s(6s² + 5s + 1)] = 0
```

- Polos de malha aberta: `0`, `−1/3`, `−1/2`. Zero: `−Ki/Kp = −1/Ti = −0,2667`.
- Eixo real: o LGR ocupa `[−0,2667; 0]` (ramo de 0 até o zero) e `[−0,5; −1/3]`.
- Dois ramos (`n − m = 2`) partem de `−1/3` e `−1/2`, encontram-se em `s = −0,400` (para `Kp = 3`) e seguem para assíntotas a ±90°. O centroide fica em `(0 − 1/3 − 1/2 + 0,2667)/2 = −0,283`.
- Todos os ramos permanecem no semiplano esquerdo para qualquer `Kp > 0`. Isso confirma o Routh: com `1/Ti = 0,2667 < 0,833`, a condição `Ki < 20,83 + 0,833Kp` vale sempre. Daí `MG = ∞`.
- Aumentar `Kp` com `Ti` fixo **não acelera** o par indefinidamente: sua parte real tende a −0,283, e só o amortecimento cai.
- Polos adotados (Kp = 24): **`−0,304 ± j0,312` e `−0,225` s⁻¹**. O par fica dentro da região `ζ ≥ 0,59` e `σ ≥ 0,222`; o polo real fica perto do zero (`−0,267`), e por isso sua parcela na resposta é pequena e de sinal oposto ao sobressinal.

![LGR do PI](../../figures/pi/lgr_pi.png)

## 20. Resposta ao degrau de 25 pp (40% → 65%)

| Indicador | Linear | Restrito (Ts = 0,1 s, saturação, inteiro) | Requisito |
|---|---|---|---|
| Tempo de subida | 5,72 s | 5,65 s | ≤ 8 s |
| Tempo de acomodação (2%) | 8,76 s | 8,55 s | ≤ 18 s |
| Sobressinal | 0,93% | 1,47% | ≤ 10% |
| Erro em regime | 0 pp | 0 pp | ≤ 1 pp |

Na escala absoluta, a CPU parte de 40%, cruza 42,5% em t ≈ 1,3 s e 62,5% em t ≈ 7,0 s (10% e 90% da variação), atinge o pico de **65,23% em t ≈ 11,6 s** e permanece na faixa **64,5–65,5%** a partir de 8,8 s. O valor final é exatamente 65%, pois `T(0) = 1`.

![Resposta do PI](../../figures/pi/resposta_pi.png)

## 21. Bode e margens

```text
∠L(jω) = −90° + arctan(3,75ω) − arctan(2ω) − arctan(3ω)
```

Como `arctan(3,75ω) > arctan(3ω)` para todo `ω > 0`, vale `∠L > −90° − arctan(2ω) > −180°`. A fase **nunca cruza −180°**, então **MG = ∞**. O módulo cruza 0 dB em **ωc = 0,251 rad/s**, onde a fase é −110,4°: **MF = 69,6°**, acima de 45°. A inclinação de −20 dB/década em baixa frequência (integrador) mostra o ganho DC infinito que zera o erro estacionário. Em alta frequência, a inclinação de −40 dB/década atenua ruídos de medição.

![Bode do PI](../../figures/pi/bode_pi.png)

## 22. Esforço de controle, saturação, arredondamento e windup

**Limite solicitado no modelo linear.** O comando tem quatro momentos:

- Em `t = 0⁺`, `u = Kp·25 = 600` (`L_s = 900`).
- Atinge o pico de **773 em t ≈ 2,6 s** (`L_s = 1.073`) e converge para 625 (`L_s = 925`).
- Em `t = 45 s`, cai instantaneamente `Kp·8 = 192` (`L_s = 733`) e chega ao mínimo de **378** em t ≈ 47,6 s (`L_s = 678`).
- Termina em `425 = 17/0,04` (`L_s = 725`).

Assim, **`L_s ∈ [678; 1.073]` ⊂ [300; 1.200]**: o PI adotado **não satura**, e o modelo restrito acompanha o linear. A diferença entre os dois vem do período de amostragem, não da saturação.

**Implementação restrita.** Em cada período `Ts = 0,1 s`, o controlador executa:

1. `e = 25 − z`;
2. `v = Kp·e + Ki·ξ`;
3. `L = 300 + v`;
4. satura `L` em [300, 1.200];
5. arredonda `L` para inteiro;
6. integra `ξ` com **integração condicional** (esquema de *clamping*, parecer docente §3.5): a atualização é

   ```text
   ξ[k+1] = ξ[k] + Ts·e[k]           se L não saturado,
            ξ[k] + Ts·e[k]           se L saturado e e·sgn(v_desej − L_sat) < 0 (o erro afasta da saturação),
            ξ[k]                     caso contrário (congela).
   ```

   Alternativa clássica não implementada: *back-calculation*, `ξ[k+1] = ξ[k] + Ts(e[k] + (L_sat − v_desej)/T_t)` com ganho de anti-windup `T_t`.

**Arredondamento.** Uma requisição equivale a 0,04 pp, 25 vezes menos que a tolerância de 1 pp. Os valores de regime, 625 e 425, já são inteiros, portanto não há ciclo-limite. Em relação ao mesmo PI sem arredondamento, o desvio máximo é de **0,005 pp**.

**Período de atualização.** O desempenho degrada com Ts:

| Ts | 0,1 s | 0,5 s | 1,0 s | 2,0 s |
|---|---|---|---|---|
| Mp (%) | 1,47 | 3,95 | 7,69 | **16,76** |
| ts (s) | 8,55 | 14,10 | 15,86 | **25,12** |

Recomenda-se **Ts ≤ 0,5 s** para manter folga (`ωc·Ts ≈ 0,13`); com `Ts = 1 s` os requisitos ainda são atendidos, mas o sobressinal já chega a 7,7%. Com `Ts = 2 s` violam-se b e c.

**Windup.** O PI adotado não satura, então o windup não aparece no cenário nominal. Para avaliar o fenômeno, simulou-se um PI deliberadamente agressivo (`Kp = 55`, `Ki = 16`, ζ ≈ 0,45), cujo comando inicial `L_s = 300 + 55·25 = 1.675` excede 1.200:

| Cenário (PI agressivo) | Mp (%) | ts (s) | L_s desejado máx. |
|---|---|---|---|
| Linear, sem saturação | 19,21 | 13,62 | 1.849 |
| Saturado, **sem anti-windup** | **27,15** | 15,46 | 2.007 |
| Saturado + integração condicional | 0,00 | 14,52 | 1.675 |
| Saturado + retrocálculo (Tt = Ti) | 9,51 | 14,67 | 1.780 |

Sem anti-windup, a integral continua acumulando enquanto `L_s` está preso em 1.200. O comando desejado chega a 2.007, e a CPU ultrapassa a referência (27% de sobressinal) até descarregar esse excesso. A integração condicional elimina o efeito. Por isso o PI implementado a mantém ativa, mesmo sem saturar no cenário nominal. A proteção também cobre o limite inferior: após a perturbação, o comando cai cerca de 31 requisições por pp de perturbação, então uma perturbação acima de **≈ 20 pp** levaria `L_s` a 300.

![Windup](../../figures/pi/windup_pi.png)

## 23. Rejeição da perturbação de +8 pp

```text
Z(s)/D(s) = S(s) = (6s³ + 5s² + s)/(6s³ + 5s² + 1,96s + 0,256)
```

- **S(0) = 0**: o fator `s` no numerador, vindo do integrador, anula o erro estacionário. O limite volta a `L_s = 725`, e a CPU retorna a 65%.
- **S(∞) = 1**: no instante `t = 45 s`, a CPU salta para **73%** (desvio de 8 pp). Como `G` é estritamente própria, **nenhum controlador causal** reduz esse pico instantâneo de uma perturbação aditiva na saída. A diferença entre controladores está na recuperação.
- O PI volta à faixa 65 ± 0,5% em **7,63 s** no modelo linear (7,54 s no restrito). O subsinal mínimo é de 64,93% em t ≈ 56,6 s, e o erro em t = 90 s é nulo. A integral do erro absoluto após 45 s vale 31,7 pp·s.
- Em malha aberta, com `u = 625` fixo, a CPU permaneceria em 73%. Um controlador sem integral com o mesmo `Kp = 24` deixaria `8/(1 + 0,96) = 4,08 pp` de erro permanente, porque nele `S(0) = 1/(1 + 0,04Kp)`.

![Perturbação](../../figures/pi/perturbacao_pi.png)

## 24. Limitações do PI

O PI adotado **atende a todos os requisitos a–f**, no modelo linear e com restrições. As limitações demonstradas são:

1. **Modo mais lento limitado estruturalmente.** A soma dos polos é `−5/6` para quaisquer ganhos (item 18.2), então nenhum PI faz todos os modos decaírem mais rápido que `e^(−5t/18)`. Isso não impede acomodação de 2% abaixo de 14 s, porque o resíduo do modo lento pode ser compensado; mas só a ação derivativa altera o coeficiente de `s²`. A seção do [PID](pid.md) mostra que, com este atuador, esse grau de liberdade a mais rende pouco.
2. **Limite físico do atuador.** Com `0 ≤ u ≤ 900`, nenhum controlador acomoda em 65% (faixa de 2%) antes de 5,85 s (demonstração no item 24 do [PID](pid.md)). O PI adotado, com 8,6–8,8 s, já fica perto desse limite.
3. **Sintonias mais agressivas violam a restrição de atuação.** Para ζ ≤ 0,6 com σ = 0,30, o limite solicitado excede 1.200. Sem anti-windup, a saturação piora o sobressinal (27% contra 19% no modelo linear, no PI agressivo).
4. **O pico da perturbação na saída é inevitável** (S(∞) = 1). O controlador só atua sobre a recuperação.
5. **Dependência do modelo.** Com ±20% em `k`, `τ₁` ou `τ₂` isoladamente, o pior caso tem `ts = 15,8 s`, `Mp = 3,9%` e `MF ≥ 65,8°`. Com os três erros de ±20% simultâneos, o pior canto chega a `ts = 19,7 s` e `Mp = 9,8%`, no limite dos requisitos. O modelo é local e hipotético, e uma implantação real exigiria identificação experimental.
6. **Implementação discreta.** Recomenda-se `Ts ≤ 0,5 s`; com `Ts = 2 s` o sobressinal e a acomodação violam os requisitos.

## Como reproduzir

```bash
.venv/bin/python -m controle_cpu.controllers.pi_analise   # figuras, pi_resultados.md e resultados/pi.json
.venv/bin/python -m controle_cpu.comparacao               # tabela do item 25
.venv/bin/python -m pytest                                # testes
```

Código: [pi.py](../../src/controle_cpu/controllers/pi.py) (projeto e PI discreto), [pi_analise.py](../../src/controle_cpu/controllers/pi_analise.py) (análises e figuras), [malha_fechada.py](../../src/controle_cpu/malha_fechada.py) e [metricas.py](../../src/controle_cpu/metricas.py) (comuns a todos os controladores).
