# PI — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.pi_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [pi.md](pi.md).

## Ganhos adotados

- `Kp = 22,00 req/pp`, `Ki = 6,600 req/(pp·s)`, `Ti = Kp/Ki = 3,3333 s`, zero do PI em `s = −0,300 s⁻¹`.
- Valores exatos da alocação (σ = 5/18, ζ = 0,7): `Kp = 21,769`, `Ki = 6,5613`.
- Equação característica: `6s³ + 5s² + 1,88s + 0,264 = 0`.
- Polos de malha fechada: `−0,2788 ± j0,2861; −0,2757` s⁻¹.
- Primeira coluna de Routh: `6,0000, 5,0000, 1,5632, 0,2640` (todos positivos ⇒ estável).
  Limite de estabilidade para `Kp = 22`: `0 < Ki < 39,17 req/(pp·s)`.
- Margens: MG = ∞ dB, MF = 66,69° em ωc = 0,2464 rad/s.

## Candidatos de sintonia (modelo linear)

O cancelamento ocorre quando o zero do PI, `−1/Ti`, coincide com um polo da planta.

| Projeto | Kp (req/pp) | Ki (req/(pp·s)) | Ti (s) | Polos de MF (s⁻¹) | tr (s) | ts (s) | Mp (%) | MF (°) | L_s máx (req.) | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|
| Ti = τ₁ = 2 s (cancela −1/2), ζ = 0,7 | 8,50 | 4,252 | 2,000 | −0,500; −0,167 ± j0,170 | 8,93 | 25,11 | 4,60 | 65,2 | 978 | **não** (a, b) |
| Ti = τ₂ = 3 s (cancela −1/3), ζ = 0,7 | 19,13 | 6,378 | 3,000 | −0,333; −0,250 ± j0,255 | 5,95 | 16,74 | 4,60 | 65,2 | 1048 | sim |
| σ = 5/18, ζ = 0,6 | 30,30 | 8,931 | 3,393 | −0,278; −0,278 ± j0,370 | 4,19 | 12,68 | 7,83 | 60,9 | 1252 | **não** (f) |
| σ = 5/18, ζ = 0,7 (exato) | 21,77 | 6,561 | 3,318 | −0,278 ± j0,283; −0,278 | 5,70 | 14,53 | 3,29 | 66,7 | 1065 | sim |
| σ = 5/18, ζ = 0,8 | 16,23 | 5,023 | 3,231 | −0,278 ± j0,208; −0,278 | 7,65 | 11,89 | 0,81 | 70,9 | 966 | sim |
| **Adotado** (arredondado) | 22,00 | 6,600 | 3,333 | −0,279 ± j0,286; −0,276 | 5,66 | 14,41 | 3,30 | 66,7 | 1069 | sim |

## Desempenho do PI adotado

Linear: `C(s)` contínuo, sem limites. Restrito: PI discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200], arredondamento para inteiro e integração condicional.

| Cenário | tr (s) | ts (s) | Mp (%) | Erro antes de 45 s (pp) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | L_s máx/mín (req.) | Saturou? |
|---|---|---|---|---|---|---|---|---|---|
| Linear | 5,66 | 14,41 | 3,30 | 0,000 | 8,00 | 7,53 | 0,000 | 1069 / 679 | não |
| Restrito (saturação + inteiro) | 5,60 | 14,90 | 3,92 | 0,000 | 8,00 | 7,46 | 0,000 | 1074 / 678 | não |
| Restrito, sem arredondamento | 5,60 | 14,90 | 3,92 | 0,000 | 8,00 | 7,45 | 0,000 | 1074 / 677 | não |

Escala absoluta: CPU final `40 + 25 = 65%`; pico de `73,00%` no instante da perturbação
(sobressinal da referência: `65,82%`).
Efeito do limite inteiro: desvio máximo de `0,008 pp` em relação ao mesmo PI sem arredondamento; oscilação residual em 80–90 s de `0,0007 pp` (pico a pico).

### Atendimento aos requisitos (linear / restrito)

| Requisito | Valor (linear / restrito) | Linear | Restrito |
|---|---|---|---|
| a. Subida 10–90% | ≤ 8 s → 5,66 / 5,60 s | sim | sim |
| b. Acomodação 2% | ≤ 18 s → 14,41 / 14,90 s | sim | sim |
| c. Sobressinal | ≤ 10% → 3,30 / 3,92% | sim | sim |
| d. Erro em regime | ≤ 1 pp → 0,000 / 0,000 pp | sim | sim |
| e. Margem de fase | ≥ 45° → 66,7° | sim | sim |
| f. Limite 300–1.200 | 679–1069 / 678–1074 req. | sim | sim |

## Robustez a erros de modelo (ganhos fixos, linear)

| Planta | tr adotado | ts adotado | Mp adotado | MF adotado | tr cancel. | ts cancel. | Mp cancel. | MF cancel. |
|---|---|---|---|---|---|---|---|---|
| Nominal | 5,66 | 14,41 | 3,30 | 66,7 | 5,95 | 16,74 | 4,60 | 65,2 |
| k −20% | 7,22 | 11,21 | 0,79 | 70,7 | 7,52 | 11,34 | 1,93 | 69,1 |
| k +20% | 4,72 | 13,67 | 6,06 | 63,1 | 4,99 | 15,33 | 7,35 | 61,7 |
| τ₁ −20% | 5,72 | 8,90 | 0,62 | 70,8 | 6,02 | 9,08 | 1,93 | 69,1 |
| τ₁ +20% | 5,70 | 16,69 | 6,06 | 63,2 | 5,99 | 18,40 | 7,35 | 61,7 |
| τ₂ −20% | 5,56 | 8,82 | 0,00 | 71,3 | 5,86 | 8,97 | 1,13 | 69,7 |
| τ₂ +20% | 5,84 | 17,77 | 6,43 | 62,9 | 6,12 | 19,41 | 7,78 | 61,4 |

"Adotado": Kp = 22, Ki = 6,6. "Cancel.": Ti = 3 s, Kp = 19,13. Tempos em s, Mp em %, MF em graus.

## Período de atualização do controlador (sem saturação nem arredondamento)

| Ts (s) | tr (s) | ts (s) | Mp (%) | Recuperação (s) | Desvio máx. vs. contínuo (pp) |
|---|---|---|---|---|---|
| 0,1 | 5,60 | 14,90 | 3,92 | 7,45 | 0,170 |
| 0,5 | 5,39 | 16,22 | 6,74 | 12,33 | 0,903 |
| 1,0 | 5,22 | 17,19 | 10,92 | 14,66 | 1,937 |
| 2,0 | 5,15 | 27,64 | 20,96 | 18,00 | 4,374 |

## Windup: PI agressivo (Kp = 55, Ki = 16), apenas demonstrativo

| Cenário | tr (s) | ts (s) | Mp (%) | L_s desejado máx. (req.) | Tempo saturado (%) |
|---|---|---|---|---|---|
| Linear (sem saturação) | 2,57 | 13,62 | 19,21 | 1849 | 0,00 |
| Saturado, anti-windup: nenhum | 4,21 | 15,46 | 27,15 | 2007 | 9,0 |
| Saturado, anti-windup: integração condicional | 4,89 | 14,52 | 0,00 | 1675 | 2,7 |
| Saturado, anti-windup: retrocálculo (Tt = Ti) | 4,21 | 14,67 | 9,51 | 1780 | 5,5 |
