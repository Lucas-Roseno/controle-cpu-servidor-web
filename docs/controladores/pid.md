# Controlador PID — itens 16 a 24

Responsável: Integrante 5. A planta e as unidades são as de [modelagem.md](../modelagem.md). Os números abaixo são reproduzidos por `python -m controle_cpu.controllers.pid_analise` e detalhados em [pid_resultados.md](pid_resultados.md); as figuras estão em [`figures/pid/`](../../figures/pid/). Os parâmetros são hipotéticos.

**Resultado central.** O PID adotado atende a–f nos modelos linear e restrito. A ação derivativa, porém, rende muito pouco nesta planta: o atuador só tem 275 requisições de folga acima do equilíbrio (625 de 900). O item 24 demonstra que nenhum controlador acomoda em 65% (faixa de 2%) antes de 5,85 s e que o salto permitido no comando limita o avanço de fase da derivada a menos de 10°. Por isso o PID fica praticamente empatado com o PI, que é mais simples.

## 16. Requisitos e estratégia

O degrau de referência é de 25 pp (40% para 65% de CPU); a perturbação de +8 pp entra **na saída da planta** em 45 s. Metas: subida 10–90% ≤ 8 s, acomodação em 2% ≤ 18 s, sobressinal ≤ 10%, erro em regime ≤ 1 pp, margem de fase preferencial ≥ 45° e limite solicitado de 300 a 1.200 requisições.

Estratégia, conforme a orientação do enunciado:

1. **Alocação de polos de terceira ordem** no PID ideal, para escolher onde ficam os polos e obter `Kp`, `Ki` e `Kd` em forma fechada.
2. **Filtro derivativo** `Tf` escolhido pelo atuador: o salto inicial do comando é `u(0⁺) = 25·C(∞)`, com `C(∞) = Kp + Kd/Tf`. Como `u ≤ 900`, exige-se `C(∞) ≤ 36 req/pp`.
3. Verificação por simulação da malha **filtrada** (de quarta ordem), linear e com restrições.

## 17. Funções de transferência

```text
C(s) = Kp + Ki/s + Kd·s/(Tf·s + 1)
     = [(Kp·Tf + Kd)s² + (Kp + Ki·Tf)s + Ki] / [s(Tf·s + 1)]
L(s) = C(s)G(s);  T(s) = L(s)/(1+L(s));  S(s) = 1/(1+L(s))
Z(s) = T(s)R(s) + S(s)D(s);  U(s) = C(s)S(s)[R(s) − D(s)]
```

Unidades: `Kp` em req/pp, `Ki` em req/(pp·s), `Kd` em req·s/pp e `Tf` em s. O PID ideal (`Tf = 0`) é impróprio; o filtro torna `C(s)` própria. Com os ganhos adotados `Kp = 26`, `Ki = 7,2`, `Kd = 10` e `Tf = 1,25 s`:

```text
C(s) = (42,5s² + 35s + 7,2)/(1,25s² + s)          zeros em −0,400 e −0,4235 s⁻¹
L(s) = 0,04(42,5s² + 35s + 7,2) / [s(1,25s + 1)(6s² + 5s + 1)]
Δf(s) = 7,5s⁴ + 12,25s³ + 7,95s² + 2,4s + 0,288
T(s) = (1,7s² + 1,4s + 0,288)/Δf(s)
S(s) = s(1,25s + 1)(6s² + 5s + 1)/Δf(s) = (7,5s⁴ + 12,25s³ + 6,25s² + s)/Δf(s)
```

## 18. Alocação de polos, ganhos e estabilidade

### 18.1 Alocação no PID ideal

Com `Tf = 0`, a equação característica é `6s³ + (5 + 0,04Kd)s² + (1 + 0,04Kp)s + 0,04Ki = 0`. Diferentemente do PI, o coeficiente de `s²` agora depende de `Kd`: a soma dos polos passa a `−(5 + 0,04Kd)/6` e deixa de estar presa em `−5/6`. Igualando a `6(s + p₃)(s² + 2σs + ωₙ²)`:

```text
Kd = [6(2σ + p₃) − 5]/0,04
Kp = [6(ωₙ² + 2σp₃) − 1]/0,04
Ki = 6ωₙ²p₃/0,04
```

Escolhem-se **os três polos com parte real −0,30 s⁻¹**: `σ = p₃ = 0,30` e `ζ = 0,75` (`ωₙ = 0,40 rad/s`). Isso é o que o PI não consegue: com soma fixa em `−5/6`, o PI com par em −0,30 obriga o terceiro polo a −0,233. Os polos ideais ficam em `−0,30 ± j0,2646` e `−0,30`, e a alocação dá exatamente

```text
Kd = (6·0,9 − 5)/0,04 = 10 req·s/pp
Kp = (6·0,34 − 1)/0,04 = 26 req/pp
Ki = 6·0,16·0,30/0,04 = 7,2 req/(pp·s)
```

O ζ = 0,75 deixa folga sobre `ζ ≥ 0,591` para acomodar o efeito dos zeros do controlador.

### 18.2 Filtro derivativo escolhido pelo atuador

O comando salta `25·C(∞)` no degrau de referência e `−8·C(∞)` no degrau de perturbação. Com `C(∞) = 34 req/pp`, o salto inicial é de 850 requisições (`L_s = 1.150`), com 50 de folga até 1.200. Daí

```text
Tf = Kd/(C(∞) − Kp) = 10/(34 − 26) = 1,25 s     (polo do filtro em −0,8 s⁻¹)
N = Kd/(Kp·Tf) = 0,308
```

Esse filtro é **lento**: seu polo fica só 2,7 vezes acima dos polos alocados. Um filtro "usual" (`N` entre 5 e 20) daria `C(∞) = Kp(1 + N) ≥ 156 req/pp` e um salto de pelo menos 3.900 requisições. Com o filtro lento, a malha real de quarta ordem tem polos `−0,450 ± j0,194` e `−0,367 ± j0,160` s⁻¹, diferentes dos polos ideais. Por isso a alocação serve para sintetizar os ganhos, e o desempenho é aferido na transferência filtrada.

### 18.3 Estabilidade (Routh-Hurwitz)

Para `Δf(s) = 7,5s⁴ + 12,25s³ + 7,95s² + 2,4s + 0,288`, a primeira coluna de Routh é `7,5; 12,25; 6,4806; 1,8556; 0,288`. Todos os termos são positivos, logo a malha é assintoticamente estável, o que concorda com os polos acima.

### 18.4 Alternativas: polos ideais mais rápidos

Para avaliar se vale acelerar, repetiu-se o mesmo procedimento com `ζ = 0,75`, `p₃ = σ` e polo do filtro em `(8/3)σ` (que reproduz o adotado em σ = 0,30):

| σ (s⁻¹) | Kp | Kd | C(∞) | L_s mín/máx linear | ts linear (s) | ts com saturação (s) | Atende a–f (linear)? |
|---|---|---|---|---|---|---|---|
| 0,28 | 19,4 | 1,0 | 20,2 | 698 / 1.011 | 9,83 | 14,75 | sim |
| 0,29 | 22,7 | 5,5 | 26,9 | 686 / 1.047 | 9,11 | 13,03 | sim |
| **0,30 (adotado)** | **26,0** | **10,0** | **34,0** | **652 / 1.153** | **8,42** | **8,20** | **sim** |
| 0,31 | 29,5 | 14,5 | 41,4 | 593 / 1.336 | 7,75 | 9,47 | **não** (f) |
| 0,32 | 33,0 | 19,0 | 49,2 | 531 / 1.531 | 7,10 | 11,21 | **não** (f) |
| 0,35 | 44,4 | 32,5 | 74,7 | 327 / 2.169 | 5,30 | 11,72 | **não** (f) |
| 0,40 | 65,7 | 55,0 | 124,3 | −70 / 3.408 | 6,42 | 10,29 | **não** (f) |
| 0,50 | 116,7 | 100,0 | 250,0 | −1.075 / 6.550 | 4,87 | 8,34 | **não** (c, f) |

A partir de σ = 0,31, o modelo linear pede mais de 1.200 requisições; os tempos lineares abaixo de 5,85 s (σ = 0,35 e 0,50) só existem porque ignoram o limite físico. Com saturação, nenhuma dessas sintonias supera o adotado. Abaixo de σ = 0,30, o filtro e a derivada mais fracos deixam a resposta restrita mais lenta. **σ = 0,30 é o ponto mais rápido que ainda respeita a faixa sem saturar.**

![Espaço de projeto do PID](../../figures/pid/espaco_projeto_pid.png)

## 19. LGR compensado

O [LGR do PID filtrado](../../figures/pid/lgr_pid.png) varia um fator escalar `λ ≥ 0` multiplicando o controlador inteiro, `1 + λ·C(s)G(s) = 0`, mantendo as proporções entre `Kp`, `Ki`, `Kd` e `Tf`.

- Polos de malha aberta: `0` (integrador), `−1/3`, `−1/2` (planta) e `−0,8` (filtro). Zeros: `−0,400` e `−0,4235`.
- Eixo real: o LGR ocupa `[−1/3; 0]` e `[−0,8; −1/2]`, além do pequeno trecho `[−0,4235; −0,400]` entre os zeros.
- Com `n − m = 2`, dois ramos vão para assíntotas a ±90° com centroide em `(0 − 1/3 − 1/2 − 0,8 + 0,400 + 0,4235)/2 = −0,405`; os outros dois terminam nos zeros.
- Nenhum ramo cruza para o semiplano direito, o que concorda com o Routh e com `MG = ∞`.
- Em `λ = 1` estão os polos adotados `−0,450 ± j0,194` e `−0,367 ± j0,160` s⁻¹. O par mais lento fica perto dos zeros do controlador, por isso sua parcela na resposta é pequena.

![LGR do PID](../../figures/pid/lgr_pid.png)

## 20. Resposta ao degrau de referência

| Cenário | Subida 10–90% | Acomodação 2% | Sobressinal | Erro em regime | CPU final antes de 45 s |
|---|---:|---:|---:|---:|---:|
| Linear | 5,50 s | 8,42 s | 1,44% | 0 pp | 65% |
| Restrito (`Ts = 0,1 s`, saturação, inteiro) | 5,41 s | 8,20 s | 1,85% | 0 pp | 65% |

Na escala absoluta, a CPU sobe de 40% para 65% sem ultrapassar 65,5%. A integral garante `T(0) = 1`. No instante do degrau de perturbação, a CPU sobe de 65% para 73%, salto direto que decorre de `S(∞) = 1`.

![Resposta do PID](../../figures/pid/resposta_pid.png)

## 21. Bode e margens

```text
∠L(jω) = −90° + arctan(2,5ω) + arctan(2,361ω) − arctan(1,25ω) − arctan(2ω) − arctan(3ω)
```

Como `arctan(2,5ω) > arctan(2ω)` e `arctan(2,361ω) > arctan(1,25ω)` para `ω > 0`, vale `∠L > −90° − arctan(3ω) > −180°`: a fase nunca cruza −180° e **MG = ∞**. O módulo cruza 0 dB em **ωc = 0,267 rad/s**, com **MF = 70,7°**, acima de 45°. Essas margens pertencem ao **modelo linear contínuo**; não são margens do sistema saturado.

![Bode do PID](../../figures/pid/bode_pid.png)

## 22. Esforço, saturação, inteiro, filtro e windup

**Limite solicitado no modelo linear.** Em `t = 0⁺`, `u = 25·C(∞) = 850` (`L_s = 1.150`); o máximo é 1.153 e o comando converge para 625 (`L_s = 925`). Em `t = 45 s`, cai `8·C(∞) = 272` de imediato (`L_s ≈ 653`) e termina em 425 (`L_s = 725`). Logo **`L_s ∈ [652; 1.153]`** e não há saturação nominal. Na simulação discreta com saturação e arredondamento, o limite aplicado fica entre **654 e 1.146**; o desvio causado pelo arredondamento é de 0,008 pp.

**Implementação discreta.** Em cada `Ts = 0,1 s`: `e = 25 − z`; derivada filtrada por Euler regressivo `D[k] = [Tf·D[k−1] + Kd(e[k] − e[k−1])]/(Tf + Ts)`; `v = Kp·e + Ki·ξ + D`; `L = 300 + v`; saturação em [300, 1.200]; arredondamento para inteiro; integral por Euler progressivo com **integração condicional** (congela quando o comando está saturado e o erro o empurraria mais para fora).

**Período de atualização.** Com `Ts = 0,5 s`, `ts = 14,9 s`; com `Ts = 1 s`, `ts = 16,3 s` e `Mp = 7,5%`; com `Ts = 2 s`, `ts = 23,3 s` e `Mp = 16,8%`, violando b e c. Recomenda-se `Ts ≤ 0,5 s`.

**Filtragem derivativa e ruído.** O filtro limita o ganho de alta frequência a `C(∞) = 34 req/pp`, contra 24 do PI. Com um ruído hipotético de medição de 0,2 pp (o modelo base não tem ruído), o desvio-padrão do limite solicitado entre 20 e 45 s é de **6,7 requisições no PID** e **4,8 no PI**, cerca de 40% maior. O PID ideal sem filtro amplificaria o ruído sem limite.

**Windup.** No cenário nominal não há saturação. Um ensaio adicional usa referência de 80% até 30 s e 65% depois: 80% excede o máximo estacionário de `40 + 0,04·900 = 76%`, então o comando satura. Sem anti-windup, o comando desejado chega a 2.574 requisições e a CPU continua presa em 76% depois da troca de referência, sem voltar à faixa de 65 ± 0,5% antes de 45 s. Com integração condicional, o desejado não passa de 1.636 e a CPU volta à faixa 13,1 s após a troca. Esse ensaio demonstra o mecanismo; suas métricas não entram na tabela do item 25.

![Windup do PID](../../figures/pid/windup_pid.png)

## 23. Rejeição da perturbação

A perturbação é aditiva na saída e permanece de 45 a 90 s. O salto inicial é de 8 pp em ambos os cenários; o PID não pode antecipá-lo. A ação integral leva `S(0) = 0` e remove o efeito constante em regime. A CPU retorna à faixa de 65 ± 0,5% em **7,25 s** no modelo linear e **7,13 s** no restrito, contra 7,63 s e 7,54 s do PI. O erro em 90 s é nulo.

![Perturbação](../../figures/pid/perturbacao_pid.png)

## 24. Limitações demonstradas

**Teorema 1 (limite físico de rapidez, qualquer controlador).** Seja `u(τ)` **qualquer sinal admissível** com `0 ≤ u(τ) ≤ 900` para todo `τ ≥ 0`, e sejam nulas as condições iniciais da planta. Então, para todo `t ≥ 0` e todo controlador causal,

```text
y(t) ≤ 0,04·900·[1 + 2e^(−t/2) − 3e^(−t/3)] = 36[1 + 2e^(−t/2) − 3e^(−t/3)]  pp.
```

*Demonstração.* Pela convolução, `y(t) = ∫₀ᵗ g(t − τ)u(τ)dτ`, com `g(t) = 0,04(e^(−t/3) − e^(−t/2))`. Como `g(t) ≥ 0` para `t ≥ 0` (duas etapas de primeira ordem em cascata) e `u(τ) ≤ 900` por hipótese, `y(t) ≤ 900·∫₀ᵗ g(τ)dτ`, que é a resposta ao degrau de amplitude 900. ∎

*Observação (parecer docente §3.7).* A hipótese `u ≥ 0` é essencial: a prova usa `g ≥ 0`, de modo que a cota só vale para sinais não-negativos. No problema, essa hipótese é automática, pois `L_s ∈ [300, 1200]` implica `u = L_s − 300 ∈ [0, 900]`. Se o atuador pudesse comandar `u < 0`, a cota `900·∫g` ainda seria um teto, mas acelerar a subida acima dele exigiria `u > 900`, proibido por hipótese.

Para entrar na faixa de 2% é preciso `y ≥ 24,5 pp`, o que só ocorre para **`t ≥ 5,85 s`**; para 90% (22,5 pp), `t ≥ 5,26 s`. Portanto **nenhum controlador causal, de qualquer estrutura, acomoda em 65% (faixa de 2%) antes de 5,85 s** com este atuador. PI e PID adotados acomodam em 8,2–8,8 s, ou seja, a menos de 3 s do mínimo absoluto.

![Limite do atuador](../../figures/pid/limite_atuador_pid.png)

**Proposição 2 (avanço de fase disponível para a derivada).** A parte PD do controlador é `Kp + Kd·s/(Tf·s + 1) = Kp[(Tf + Kd/Kp)s + 1]/(Tf·s + 1)`, um avanço com razão `α = 1 + N`, `N = Kd/(Kp·Tf)`. O avanço máximo é `arcsen(N/(N + 2))`. O salto inicial exige `Kp(1 + N) ≤ 36`, isto é, `N ≤ 36/Kp − 1`. Com `Kp = 26`, `N ≤ 0,385` e o avanço fica limitado a **9,3°**; o adotado usa `N = 0,308` (7,7°). A derivada não consegue ser o "derivativo forte" de um PID clássico sem saturar o atuador logo no primeiro instante.

**Evidência computacional.** A varredura do item 18.4 mostra que polos mais rápidos exigem `L_s` muito acima de 1.200 e, com saturação, não melhoram a acomodação. Frente ao PI adotado (`Kp = 24`, `Ki = 6,4`), no cenário restrito:

| | PI | PID | Diferença |
|---|---:|---:|---|
| Acomodação (s) | 8,55 | 8,20 | −0,35 s |
| Sobressinal (%) | 1,47 | 1,85 | +0,38 pp |
| Recuperação após 45 s (s) | 7,54 | 7,13 | −0,41 s |
| L_s máximo aplicado | 1.076 | 1.146 | 70 requisições a menos de folga |
| Desvio-padrão do comando com ruído (req.) | 4,8 | 6,7 | +40% |
| Pior canto ±20% (ts / Mp) | 19,7 s / 9,8% | 20,6 s / 9,3% | equivalentes |
| Parâmetros a sintonizar | 2 | 4 | `Kd` e `Tf` a mais |

O ganho de cerca de 0,4 s na acomodação e na recuperação vem acompanhado de mais ruído no comando, menos folga de atuação e dois parâmetros a mais.

**Outras condições de validade.** O resultado depende dos parâmetros didáticos, da medição ideal e de `Ts ≤ 0,5 s`. Ruído real, atraso e dinâmica não modelada tendem a penalizar mais a derivada do que a integral. A margem de fase linear não garante estabilidade em qualquer condição saturada; com `u ≤ 900`, a CPU estacionária sem perturbação não pode exceder `40 + 36 = 76%` neste modelo.

## Reprodução

```bash
.venv/bin/python -m controle_cpu.controllers.pid_analise   # figuras, pid_resultados.md e resultados/pid.json
.venv/bin/python -m controle_cpu.comparacao                # tabela do item 25
.venv/bin/python -m controle_cpu.graficos_comparativos     # gráficos do item 26
.venv/bin/python -m pytest -q
```

Código: [pid.py](../../src/controle_cpu/controllers/pid.py) (alocação, filtro, limite do atuador e PID discreto) e [pid_analise.py](../../src/controle_cpu/controllers/pid_analise.py) (análises e figuras).
