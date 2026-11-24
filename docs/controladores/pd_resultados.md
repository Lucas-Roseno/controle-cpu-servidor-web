# PD — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pd_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pd.md](pd.md).

## Ganhos adotados

- `Kp = 12,00 req/pp`, `Td = 1,50 s`, `N = 1` ⇒ `Tf = Td/N = 1,50 s`, `Kd = Kp·Td = 18,0 req·s/pp`.
- `C(s) = Kp[(Td + Tf)s + 1]/(Tf·s + 1) = 12(3s + 1)/(1,5s + 1)`; ganho em alta frequência `C(∞) = Kp(1 + N) = 24 req/pp`.
- Zero do PD em `−0,333 s⁻¹` (cancela o polo da planta em −1/τ₂); polo do filtro em `−0,667 s⁻¹`.
- Equação característica: `9,0s³ + 13,5s² + 7,94s + 1,48 = 0`.
- Polos de malha fechada: `−0,5833 ± j0,3912; −0,3333` s⁻¹ (o par complexo e o polo −1/3, que a malha de r para z não excita).
- Malha reduzida de 2ª ordem (r → z): `ωₙ = 0,7024 rad/s`, `ζ = 0,8305`.
- Primeira coluna de Routh: `9,0000, 13,5000, 6,9533, 1,4800` (todos positivos ⇒ estável).
- Margens: MG = ∞ e MF = ∞ (sem cruzamento: `|L(0)| = k·Kp = 0,48 < 1`).

## Limites teóricos do PD (sem integrador)

- Erro de regime para degrau de referência: `e∞ = 25/(1 + 0,04Kp)`. Para `e∞ ≤ 1 pp` seria preciso `Kp ≥ 600 req/pp`.
- Salto da referência: `u(0⁺) = 25·Kp(1 + N) ≤ 900` ⇒ `Kp(1 + N) ≤ 36 req/pp`.
- Maior `Kp` com comando linear em [300, 1.200] no cenário completo (incluindo o salto de 8 pp em t = 45 s): N = 0,5 → 24,00; N = 1,0 → 14,06; N = 1,5 → 6,25; N = 2,0 → 1,04 req/pp.
- Valor adotado: erro de regime `16,89 pp`; CPU em regime `48,11%` antes da perturbação e `53,51%` depois (aumento de `5,41 pp`).

## Candidatos de sintonia (modelo linear)

Erro de regime = 25 pp − valor final. L_s máx/mín são os limites solicitados no modelo linear.

| Projeto | Kp (req/pp) | Td (s) | N | Tf (s) | Polos de MF (s⁻¹) | Erro regime (pp) | tr (s) | ts (s) | Mp (%) | L_s máx / mín | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Adotado**: cancela −1/τ₂, N = 1 | 12,00 | 1,500 | 1 | 1,500 | −0,583 ± j0,391; −0,333 | 16,89 | 3,68 | 5,71 | 0,92 | 900 / 311 | **não** (d) |
| Cancela −1/τ₂, N = 1, Kp no limite (14,06) | 14,06 | 1,500 | 1 | 1,500 | −0,583 ± j0,425; −0,333 | 16,00 | 3,46 | 5,30 | 1,34 | 1003 / 300 | **não** (d) |
| Cancela −1/τ₂, N = 2 | 11,00 | 2,000 | 2 | 1,000 | −0,750 ± j0,397; −0,333 | 17,36 | 3,31 | 5,34 | 0,26 | 1125 / 227 | **não** (d, f) |
| Cancela −1/τ₂, N = 10 (valor usual) | 3,00 | 2,727 | 10 | 0,273 | −3,596; −0,571; −0,333 | 22,32 | 3,93 | 7,15 | 0,00 | 1125 / 103 | **não** (d, f) |
| Cancela −1/τ₁, N = 1 | 12,00 | 1,000 | 1 | 1,000 | −0,667 ± j0,221; −0,500 | 16,89 | 4,43 | 7,48 | 0,01 | 900 / 311 | **não** (d) |
| Sem cancelamento (Td = 3 s, N = 10) | 3,00 | 3,000 | 10 | 0,300 | −3,253; −0,590; −0,324 | 22,32 | 3,40 | 5,78 | 0,29 | 1125 / 103 | **não** (d, f) |
| Kp alto, N = 1 (erro menor) | 30,00 | 1,500 | 1 | 1,500 | −0,583 ± j0,627; −0,333 | 11,36 | 2,42 | 7,01 | 5,38 | 1800 / 161 | **não** (d, f) |

## Desempenho do PD adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PD discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200] e arredondamento para inteiro.

| Cenário | tr (s) | ts (s) | Mp (%) | Erro antes de 45 s (pp) | Erro em 90 s (pp) | L_s máx/mín (req.) | Saturou? |
|---|---|---|---|---|---|---|---|
| Linear | 3,68 | 5,71 | 0,92 | 16,892 | 11,486 | 900 / 311 | não |
| Restrito (saturação + inteiro) | 3,66 | 5,65 | 1,03 | 16,880 | 11,480 | 881 / 317 | não |
| Restrito, sem arredondamento | 3,65 | 5,61 | 1,18 | 16,892 | 11,486 | 881 / 317 | não |

Efeito isolado do limite inteiro: desvio máximo de `0,012 pp` em relação ao mesmo PD sem arredondamento.
Diferença máxima entre o modelo restrito e o linear: `0,030 pp`.

### Atendimento aos requisitos (linear / restrito)

| Requisito | Valor (linear / restrito) | Linear | Restrito |
|---|---|---|---|
| a. Subida 10–90% | ≤ 8 s → 3,68 / 3,66 s | sim | sim |
| b. Acomodação 2% | ≤ 18 s → 5,71 / 5,65 s | sim | sim |
| c. Sobressinal | ≤ 10% → 0,92 / 1,03% | sim | sim |
| d. Erro em regime | ≤ 1 pp → 16,89 / 16,88 pp | **não** | **não** |
| e. Margem de fase | ≥ 45° → sem cruzamento de 0 dB (|L| < 1): MF não definida (∞) | sim | sim |
| f. Limite 300–1.200 | 311–900 / 317–881 req. | sim | sim |

## Robustez a erros de modelo (ganhos fixos, linear)

| Planta | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | L_s máx (req.) | L_s mín (req.) |
|---|---|---|---|---|---|---|
| Nominal | 3,68 | 5,71 | 0,92 | 16,89 | 900 | 311 |
| k −20% | 3,98 | 6,29 | 0,52 | 18,06 | 900 | 325 |
| k +20% | 3,43 | 5,24 | 1,41 | 15,86 | 900 | 298 |
| τ₁ −20% | 3,25 | 5,02 | 1,07 | 16,89 | 900 | 311 |
| τ₁ +20% | 4,13 | 6,46 | 0,70 | 16,89 | 900 | 311 |
| τ₂ −20% | 3,07 | 7,72 | 2,56 | 16,89 | 900 | 311 |
| τ₂ +20% | 4,36 | 7,16 | 0,00 | 16,89 | 900 | 311 |

Tempos em s, Mp em %. O erro de regime varia com `k`, pois `e∞ = 25/(1 + k·Kp)`.

## Período de atualização do controlador (sem saturação nem arredondamento)

| Ts (s) | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | L_s máx (req.) | L_s mín (req.) | Desvio máx. vs. contínuo (pp) |
|---|---|---|---|---|---|---|---|
| 0,1 | 3,65 | 5,61 | 1,18 | 16,892 | 881 | 317 | 0,031 |
| 0,5 | 3,52 | 8,42 | 2,36 | 16,892 | 825 | 335 | 0,158 |
| 1,0 | 3,38 | 9,58 | 4,16 | 16,892 | 780 | 349 | 0,326 |
| 2,0 | 3,22 | 10,63 | 8,56 | 16,892 | 729 | 366 | 0,838 |

## Filtro derivativo: varredura de N (Kp = 12; zero cancela −1/τ₂ ⇒ Td + Tf = 3 s)

Ruído de medição branco e gaussiano de σ = 0,2 pp, **hipotético** (o modelo base não tem ruído), com Ts = 0,1 s.
O modelo restrito usa saturação em [300, 1.200] e limite inteiro.

| N | Td (s) | Tf (s) | C(∞) (req/pp) | L_s máx lin. | L_s mín lin. | tr (s) | ts (s) | σ do comando (req.) | Tempo saturado (%) | Desvio restrito vs. linear (pp) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1,500 | 1,500 | 24 | 900 | 311 | 3,68 | 5,71 | 4,57 | 0,0 | 0,03 |
| 2 | 2,000 | 1,000 | 36 | 1200 | 215 | 3,21 | 5,12 | 6,70 | 0,6 | 0,11 |
| 5 | 2,500 | 0,500 | 72 | 2100 | −73 | 2,87 | 5,05 | 12,51 | 1,2 | 0,76 |
| 10 | 2,727 | 0,273 | 132 | 3600 | −553 | 2,85 | 5,18 | 20,70 | 1,1 | 1,64 |
| 20 | 2,857 | 0,143 | 252 | 6600 | −1513 | 2,89 | 5,24 | 33,15 | 1,0 | 2,40 |
| 50 | 2,941 | 0,059 | 612 | 15600 | −4393 | 2,93 | 5,27 | 54,56 | 0,7 | 3,06 |
