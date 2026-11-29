# P — resultados numéricos gerados

> Arquivo **gerado** por `python -m controle_cpu.controllers.p_analise`. Não editar à mão.
> Convenções das métricas: `src/controle_cpu/metricas.py`. Texto da seção: [p.md](p.md).

## Ganhos adotados

- `Kp = 20,00 req/pp`; `C(s) = 20`.
- Equação característica: `6,0s² + 5,0s + 1,80 = 0`.
- Polos de malha fechada: `−0,4167 ± j0,3555` s⁻¹.
- Frequência natural ωₙ = 0,5477 rad/s; amortecimento ζ = 0,7607.
- Primeira coluna de Routh: `6,0000, 5,0000, 1,8000` (todos positivos ⇒ estável).
- Margens: MG = ∞ e MF = ∞ — `|L(jω)| ≤ k·Kp = 0,80 < 1` em toda frequência, não há cruzamento de 0 dB nem de −180°.
- Ganho estático T(0) = k·Kp/(1 + k·Kp) = 0,4444.

## Limites teóricos do P

- Discriminante zero: Kp = 1,0417 req/pp ⇒ **ζ = 1** (resposta não oscilatória).
- Sobressinal de 10%: ζ = 0,591 ⇒ Kp = 49,52 req/pp.
- Erro em regime ≤ 1 pp: Kp ≥ 600 req/pp.
- Salto inicial do comando `u(0⁺) = 25·Kp ≤ 900`: Kp ≤ 36 req/pp.
- **Incompatibilidade**: as faixas Kp ≤ 49,52 (requisito c) e Kp ≥ 600 (requisito d) **não se intersectam**. Nenhum P atende c e d simultaneamente (Lema de incompatibilidade, item 24).
- Valor adotado: erro de regime `13,89 pp`; CPU em regime `51,11%` antes da perturbação e `55,56%` depois (aumento de `4,44 pp`).

## Candidatos de sintonia (modelo linear)

Erro de regime = 25 pp − valor final. L_s máx/mín são os limites solicitados no modelo linear.

| Projeto | Kp (req/pp) | Polos de MF (s⁻¹) | ωₙ (rad/s) | ζ | Erro regime (pp) | tr (s) | ts (s) | Mp (%) | L_s máx / mín | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|
| Kp = 0,5 (subamortecido crítico, lento) | 0,50 | −0,477; −0,357 | 0,412 | 1,011 | 24,51 | 8,27 | 14,44 | 0,00 | 312 / 308 | **não** (a, d) |
| Kp = 1,042 (ζ = 1, não oscilatório) | 1,04 | −0,417; −0,417 | 0,417 | 1,000 | 24,00 | 8,06 | 14,00 | 0,00 | 326 / 317 | **não** (a, d) |
| Kp = 5 | 5,00 | −0,417 ± j0,162 | 0,447 | 0,932 | 20,83 | 6,77 | 11,30 | 0,03 | 425 / 364 | **não** (d) |
| **Adotado** Kp = 20 | 20 | −0,417 ± j0,356 | 0,548 | 0,761 | 13,89 | 4,25 | 10,27 | 2,52 | 800 / 418 | **não** (d) |
| Kp = 49,52 (limite Mp = 10%) | 50 | −0,417 ± j0,568 | 0,705 | 0,591 | 8,39 | 2,60 | 8,41 | 10,00 | 1538 / 319 | **não** (d, f) |
| Kp = 36 (limite do salto inicial) | 36 | −0,417 ± j0,483 | 0,638 | 0,653 | 10,25 | 3,12 | 9,42 | 6,64 | 1200 / 381 | **não** (d) |
| Kp = 600 (limite para e∞ ≤ 1 pp) | 600 | −0,417 ± j1,998 | 2,041 | 0,204 | 1,00 | 0,60 | 8,40 | 51,86 | 15300 / −6567 | **não** (c, e, f) |

## Desempenho do P adotado

Linear: `C(s)` contínuo, sem limites. Restrito: P discreto com Ts = 0,1 s, saturação de `L_s` em
[300, 1.200] e arredondamento para inteiro.

| Cenário | tr (s) | ts (s) | Mp (%) | Erro antes de 45 s (pp) | Erro em 90 s (pp) | L_s máx/mín (req.) | Saturou? |
|---|---|---|---|---|---|---|---|
| Linear | 4,25 | 10,27 | 2,52 | 13,889 | 9,444 | 800 / 418 | não |
| Restrito (saturação + inteiro) | 4,21 | 10,29 | 2,62 | 13,880 | 9,440 | 800 / 418 | não |
| Restrito, sem arredondamento | 4,21 | 10,41 | 2,70 | 13,889 | 9,444 | 800 / 418 | não |

Efeito isolado do limite inteiro: desvio máximo de `0,009 pp` em relação ao mesmo P sem arredondamento.
Diferença máxima entre o modelo restrito e o linear: `0,042 pp`.

### Atendimento aos requisitos (linear / restrito)

| Requisito | Valor (linear / restrito) | Linear | Restrito |
|---|---|---|---|
| a. Subida 10–90% | ≤ 8 s → 4,25 / 4,21 s | sim | sim |
| b. Acomodação 2% | ≤ 18 s → 10,27 / 10,29 s | sim | sim |
| c. Sobressinal | ≤ 10% → 2,52 / 2,62% | sim | sim |
| d. Erro em regime | ≤ 1 pp → 13,89 / 13,88 pp | **não** | **não** |
| e. Margem de fase | ≥ 45° → ∞° | sim | sim |
| f. Limite 300–1.200 | 418–800 / 418–800 req. | sim | sim |

## Robustez a erros de modelo (ganhos fixos, linear)

| Planta | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | L_s máx (req.) | L_s mín (req.) |
|---|---|---|---|---|---|---|
| Nominal | 4,25 | 10,27 | 2,52 | 13,89 | 800 | 418 |
| k −20% | 4,70 | 7,14 | 1,58 | 15,24 | 800 | 445 |
| k +20% | 3,88 | 10,29 | 3,52 | 12,76 | 800 | 395 |
| τ₁ −20% | 3,92 | 5,92 | 1,93 | 13,89 | 800 | 418 |
| τ₁ +20% | 4,58 | 11,49 | 2,84 | 13,89 | 800 | 418 |
| τ₂ −20% | 3,73 | 9,40 | 2,88 | 13,89 | 800 | 418 |
| τ₂ +20% | 4,77 | 10,46 | 2,05 | 13,89 | 800 | 418 |

Tempos em s, Mp em %. O erro de regime varia com `k`, pois `e∞ = 25/(1 + k·Kp)`.

## Período de atualização do controlador (sem saturação nem arredondamento)

| Ts (s) | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | L_s máx (req.) | L_s mín (req.) | Desvio máx. vs. contínuo (pp) |
|---|---|---|---|---|---|---|---|
| 0,1 | 4,21 | 10,41 | 2,70 | 13,889 | 800 | 418 | 0,042 |
| 0,5 | 4,06 | 10,78 | 3,55 | 13,889 | 800 | 418 | 0,213 |
| 1,0 | 3,89 | 11,08 | 4,90 | 13,889 | 800 | 418 | 0,433 |
| 2,0 | 3,63 | 11,50 | 8,47 | 13,889 | 800 | 418 | 0,891 |
