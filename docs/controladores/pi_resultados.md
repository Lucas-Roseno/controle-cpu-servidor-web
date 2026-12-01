# PI — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pi_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pi.md](pi.md).

## Ganhos adotados

- `Kp = 24,00 req/pp`, `Ki = 6,400 req/(pp·s)`, `Ti = Kp/Ki = 3,7500 s`, zero do PI em `s = −0,267 s⁻¹`.
- Valores exatos da alocação (σ = 0,30, ζ = 0,7, p₃ = 5/6 − 2σ = 0,2333): `Kp = 23,551`, `Ki = 6,4286`.
- Equação característica: `6s³ + 5s² + 1,96s + 0,256 = 0`.
- Polos de malha fechada: `−0,3043 ± j0,3119; −0,2246` s⁻¹.
- Primeira coluna de Routh: `6,0000, 5,0000, 1,6528, 0,2560` (todos positivos ⇒ estável).
  Limite de estabilidade para `Kp = 24`: `0 < Ki < 40,83 req/(pp·s)`.
- Margens: MG = ∞ dB, MF = 69,63° em ωc = 0,2510 rad/s.

## Candidatos de sintonia (modelo linear)

O cancelamento ocorre quando o zero do PI, `−1/Ti`, coincide com um polo da planta.

| Projeto | Kp (req/pp) | Ki (req/(pp·s)) | Ti (s) | Polos de MF (s⁻¹) | tr (s) | ts (s) | Mp (%) | MF (°) | L_s máx (req.) | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|
| Ti = τ₁ = 2 s (cancela −1/2), ζ = 0,7 | 8,50 | 4,252 | 2,000 | −0,500; −0,167 ± j0,170 | 8,93 | 25,11 | 4,60 | 65,2 | 978 | **não** (a, b) |
| Ti = τ₂ = 3 s (cancela −1/3), ζ = 0,7 | 19,13 | 6,378 | 3,000 | −0,333; −0,250 ± j0,255 | 5,95 | 16,74 | 4,60 | 65,2 | 1048 | sim |
| σ = 5/18 (partes reais iguais), ζ = 0,7 | 21,77 | 6,561 | 3,318 | −0,278 ± j0,283; −0,278 | 5,70 | 14,53 | 3,29 | 66,7 | 1065 | sim |
| σ = 0,30, ζ = 0,6 | 33,50 | 8,750 | 3,829 | −0,300 ± j0,400; −0,233 | 4,11 | 11,15 | 5,56 | 63,2 | 1289 | **não** (f) |
| σ = 0,30, ζ = 0,7 (exato) | 23,55 | 6,429 | 3,663 | −0,300 ± j0,306; −0,233 | 5,72 | 8,68 | 1,37 | 69,1 | 1070 | sim |
| σ = 0,30, ζ = 0,8 | 17,09 | 4,922 | 3,473 | −0,300 ± j0,225; −0,233 | 7,85 | 12,83 | 0,00 | 72,8 | 956 | sim |
| **Adotado** (arredondado) | 24,00 | 6,400 | 3,750 | −0,304 ± j0,312; −0,225 | 5,72 | 8,76 | 0,93 | 69,6 | 1073 | sim |

## Desempenho do PI adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PI discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200], arredondamento para inteiro e integração condicional.

| Cenário | tr (s) | ts (s) | Mp (%) | Erro antes de 45 s (pp) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | L_s máx/mín (req.) | Saturou? |
|---|---|---|---|---|---|---|---|---|---|
| Linear | 5,72 | 8,76 | 0,93 | 0,000 | 8,00 | 7,63 | 0,000 | 1073 / 678 | não |
| Restrito (saturação + inteiro) | 5,65 | 8,55 | 1,47 | 0,000 | 8,00 | 7,54 | 0,000 | 1076 / 677 | não |
| Restrito, sem arredondamento | 5,65 | 8,55 | 1,47 | 0,000 | 8,00 | 7,53 | 0,000 | 1076 / 677 | não |

Escala absoluta: CPU final `40 + 25 = 65%`; pico de `73,00%` no instante da perturbação
(sobressinal da referência: `65,23%`).
Efeito do limite inteiro: desvio máximo de `0,005 pp` em relação ao mesmo PI sem arredondamento; oscilação residual em 80–90 s de `0,0005 pp` (pico a pico).

### Atendimento aos requisitos (linear / restrito)

| Requisito | Valor (linear / restrito) | Linear | Restrito |
|---|---|---|---|
| a. Subida 10–90% | ≤ 8 s → 5,72 / 5,65 s | sim | sim |
| b. Acomodação 2% | ≤ 18 s → 8,76 / 8,55 s | sim | sim |
| c. Sobressinal | ≤ 10% → 0,93 / 1,47% | sim | sim |
| d. Erro em regime | ≤ 1 pp → 0,000 / 0,000 pp | sim | sim |
| e. Margem de fase | ≥ 45° → 69,6° | sim | sim |
| f. Limite 300–1.200 | 678–1073 / 677–1076 req. | sim | sim |

## Robustez a erros de modelo (ganhos fixos, linear)

| Planta | ts adotado | Mp adotado | ts σ = 5/18 | Mp σ = 5/18 | ts cancel. | Mp cancel. | MF adotado |
|---|---|---|---|---|---|---|---|
| Nominal | 8,76 | 0,93 | 14,53 | 3,29 | 16,74 | 4,60 | 69,6 |
| k −20% | 12,96 | 0,00 | 11,28 | 0,80 | 11,34 | 1,93 | 73,8 |
| k +20% | 11,72 | 3,61 | 13,77 | 6,05 | 15,33 | 7,35 | 65,8 |
| τ₁ −20% | 10,41 | 0,00 | 8,97 | 0,64 | 9,08 | 1,93 | 73,7 |
| τ₁ +20% | 14,55 | 3,56 | 16,80 | 6,05 | 18,40 | 7,35 | 66,1 |
| τ₂ −20% | 14,32 | 0,00 | 8,89 | 0,00 | 8,97 | 1,13 | 74,1 |
| τ₂ +20% | 15,82 | 3,94 | 17,90 | 6,43 | 19,41 | 7,78 | 65,9 |
| Pior dos 8 cantos (±20% simultâneos) | 19,71 | 9,81 | 21,64 | 12,50 | 23,23 | 13,90 | 58,8 |

"Adotado": Kp = 24, Ki = 6,4. "σ = 5/18": Kp = 21,77, Ki = 6,561.
"Cancel.": Ti = 3 s, Kp = 19,13. Tempos em s, Mp em %, MF em graus.

## Período de atualização do controlador (sem saturação nem arredondamento)

| Ts (s) | tr (s) | ts (s) | Mp (%) | Recuperação (s) | Desvio máx. vs. contínuo (pp) |
|---|---|---|---|---|---|
| 0,1 | 5,65 | 8,55 | 1,47 | 7,53 | 0,155 |
| 0,5 | 5,40 | 14,10 | 3,95 | 7,20 | 0,822 |
| 1,0 | 5,20 | 15,86 | 7,69 | 12,71 | 1,758 |
| 2,0 | 5,09 | 25,12 | 16,76 | 17,00 | 3,954 |

## Windup: PI agressivo (Kp = 55, Ki = 16), apenas demonstrativo

| Cenário | tr (s) | ts (s) | Mp (%) | L_s desejado máx. (req.) | Tempo saturado (%) |
|---|---|---|---|---|---|
| Linear (sem saturação) | 2,57 | 13,62 | 19,21 | 1849 | 0,00 |
| Saturado, anti-windup: nenhum | 4,21 | 15,46 | 27,15 | 2007 | 9,0 |
| Saturado, anti-windup: integração condicional | 4,89 | 14,52 | 0,00 | 1675 | 2,7 |
| Saturado, anti-windup: retrocálculo (Tt = Ti) | 4,21 | 14,67 | 9,51 | 1780 | 5,5 |
