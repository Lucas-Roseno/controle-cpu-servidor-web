# PID — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pid_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pid.md](pid.md).

## Projeto adotado

- Polos ideais desejados: `−0,3000 ± j0,2646; −0,3000` s⁻¹ (σ = 0,30, ζ = 0,75, ωₙ = 0,4000 rad/s, p₃ = 0,30).
- Alocação exata do PID ideal: `Kp = 26,0000 req/pp`, `Ki = 7,2000 req/(pp·s)`, `Kd = 10,0000 req·s/pp`.
- Filtro escolhido para `C(∞) = Kp + Kd/Tf = 34 req/pp`: `Tf = 1,2500 s` (polo do filtro em `−0,800 s⁻¹`).
- Ganhos adotados: `Kp = 26,0`, `Ki = 7,20`, `Kd = 10,0`, `Tf = 1,25 s`; `N = Kd/(Kp·Tf) = 0,3077`; avanço de fase máximo da parte PD: `arcsen(N/(N+2)) = 7,7°`.
- `C(s) = (42,50s² + 35,00s + 7,20)/(1,25s² + 1,00s + 0,00)`; zeros do PID em `−0,4000; −0,4235` s⁻¹.
- Equação característica filtrada: `7,5000s⁴ + 12,2500s³ + 7,9500s² + 2,4000s + 0,2880 = 0`.
- Polos de malha fechada (filtrado): `−0,4500 ± j0,1936; −0,3667 ± j0,1599` s⁻¹.
- Primeira coluna de Routh: `7,5000, 12,2500, 6,4806, 1,8556, 0,2880` (todos positivos ⇒ estável).
- Margens: MG = ∞ dB, MF = 70,68° em ωc = 0,2673 rad/s.

## Desempenho do PID adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PID discreto com Ts = 0,1 s (integral por Euler progressivo,
derivada filtrada por Euler regressivo), saturação de `L_s` em [300, 1.200], arredondamento e integração condicional.

| Cenário | tr (s) | ts (s) | Mp (%) | Erro antes de 45 s (pp) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | L_s máx/mín (req.) | Saturou? |
|---|---|---|---|---|---|---|---|---|---|
| Linear | 5,50 | 8,42 | 1,44 | 0,000 | 8,00 | 7,25 | 0,000 | 1153 / 652 | não |
| Restrito (saturação + inteiro) | 5,41 | 8,20 | 1,85 | 0,000 | 8,00 | 7,13 | 0,000 | 1146 / 654 | não |
| Restrito, sem arredondamento | 5,41 | 8,20 | 1,85 | 0,000 | 8,00 | 7,13 | 0,000 | 1146 / 654 | não |

Escala absoluta: CPU final `65%`; pico de `73,00%` no instante da perturbação.
Efeito isolado do limite inteiro: desvio máximo de `0,008 pp`.

### Atendimento aos requisitos (linear / restrito)

| Requisito | Valor (linear / restrito) | Linear | Restrito |
|---|---|---|---|
| a. Subida 10–90% | ≤ 8 s → 5,50 / 5,41 s | sim | sim |
| b. Acomodação 2% | ≤ 18 s → 8,42 / 8,20 s | sim | sim |
| c. Sobressinal | ≤ 10% → 1,44 / 1,85% | sim | sim |
| d. Erro em regime | ≤ 1 pp → 0,000 / 0,000 pp | sim | sim |
| e. Margem de fase | ≥ 45° → 70,7° | sim | sim |
| f. Limite 300–1.200 | 652–1153 / 654–1146 req. | sim | sim |

## Comparação direta com o PI adotado

| Controlador | tr lin. (s) | ts lin. (s) | Mp lin. (%) | ts restr. (s) | Mp restr. (%) | Recuperação restr. (s) | MF (°) | L_s máx aplicado |
|---|---|---|---|---|---|---|---|---|
| PI (Kp = 24, Ki = 6,4) | 5,72 | 8,76 | 0,93 | 8,55 | 1,47 | 7,54 | 69,6 | 1076 |
| PID adotado | 5,50 | 8,42 | 1,44 | 8,20 | 1,85 | 7,13 | 70,7 | 1146 |

## Limite imposto pelo atuador (qualquer controlador)

Com `0 ≤ u ≤ 900`, a resposta impulsiva não negativa de `G` dá `y(t) ≤ 36[1 + 2e^(−t/2) − 3e^(−t/3)]` pp.
A CPU só pode atingir 10%, 90% e 98% da variação de 25 pp a partir de
`t = 1,05 s`, `5,26 s` e `5,85 s`.
Logo, nenhum controlador causal leva a CPU à faixa de 2% em torno de 65% antes de `5,85 s`.

## Varredura: polos ideais mais rápidos (ζ = 0,75, p₃ = σ, polo do filtro em (8/3)σ)

| σ (s⁻¹) | Kp | Ki | Kd | Tf (s) | C(∞) | L_s mín/máx linear | ts lin. (s) | Mp lin. (%) | ts restr. (s) | Mp restr. (%) | Atende a–f (linear)? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0,28 | 19,4 | 5,85 | 1,0 | 1,34 | 20,2 | 698 / 1011 | 9,83 | 1,76 | 14,75 | 2,25 | sim |
| 0,29 | 22,7 | 6,50 | 5,5 | 1,29 | 26,9 | 686 / 1047 | 9,11 | 1,58 | 13,03 | 2,04 | sim |
| 0,30 | 26,0 | 7,20 | 10,0 | 1,25 | 34,0 | 652 / 1153 | 8,42 | 1,44 | 8,20 | 1,85 | sim |
| 0,31 | 29,5 | 7,94 | 14,5 | 1,21 | 41,4 | 593 / 1336 | 7,75 | 1,33 | 9,47 | 0,34 | **não** (f) |
| 0,32 | 33,0 | 8,74 | 19,0 | 1,17 | 49,2 | 531 / 1531 | 7,10 | 1,26 | 11,21 | 0,16 | **não** (f) |
| 0,35 | 44,4 | 11,43 | 32,5 | 1,07 | 74,7 | 327 / 2169 | 5,30 | 1,32 | 11,72 | 0,24 | **não** (f) |
| 0,40 | 65,7 | 17,07 | 55,0 | 0,94 | 124,3 | −70 / 3408 | 6,42 | 4,01 | 10,29 | 0,50 | **não** (f) |
| 0,50 | 116,7 | 33,33 | 100,0 | 0,75 | 250,0 | −1075 / 6550 | 4,87 | 12,88 | 8,34 | 1,06 | **não** (c, f) |

## Robustez a erros de modelo (ganhos fixos, linear)

| Planta | ts PID (s) | Mp PID (%) | MF PID (°) | ts PI (s) | Mp PI (%) |
|---|---|---|---|---|---|
| Nominal | 8,42 | 1,44 | 70,7 | 8,76 | 0,93 |
| k −20% | 11,48 | 0,39 | 73,8 | 12,96 | 0,00 |
| k +20% | 11,84 | 2,98 | 67,8 | 11,72 | 3,61 |
| τ₁ −20% | 9,75 | 0,08 | 75,1 | 10,41 | 0,00 |
| τ₁ +20% | 15,50 | 3,85 | 66,9 | 14,55 | 3,56 |
| τ₂ −20% | 10,35 | 0,00 | 75,6 | 14,32 | 0,00 |
| τ₂ +20% | 16,90 | 4,35 | 66,6 | 15,82 | 3,94 |
| Pior dos 8 cantos (±20% simultâneos) | 20,60 | 9,26 | 60,1 | 19,71 | 9,81 |

## Período de atualização do controlador (sem saturação nem arredondamento)

| Ts (s) | tr (s) | ts (s) | Mp (%) | Recuperação (s) |
|---|---|---|---|---|
| 0,1 | 5,41 | 8,20 | 1,85 | 7,13 |
| 0,5 | 5,10 | 14,92 | 3,94 | 6,73 |
| 1,0 | 4,84 | 16,26 | 7,45 | 12,30 |
| 2,0 | 4,66 | 23,27 | 16,78 | 16,47 |

## Sensibilidade a ruído de medição (hipotético, σ = 0,2 pp, Ts = 0,1 s)

| Controlador | Ganho de alta frequência (req/pp) | Desvio-padrão de L_s em 20–45 s (req.) |
|---|---|---|
| PI adotado | 24,0 | 4,8 |
| PID adotado | 34,0 | 6,7 |

## Ensaio de windup: referência de 80% até 30 s e 65% depois

| Anti-windup | L_s desejado máx. (req.) | CPU em t = 35 s (%) | Volta a 65 ± 0,5% após 30 s em (s) |
|---|---|---|---|
| Integração condicional | 1636 | 65,84 | 13,10 |
| Sem anti-windup | 2574 | 76,00 | não volta antes de 45 s |
