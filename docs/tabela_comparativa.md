# Tabela comparativa dos controladores — item 25

> Arquivo **gerado** por `python -m controle_cpu.comparacao` a partir de `resultados/*.json`.
> Não editar à mão: atualize o JSON do controlador e rode o comando de novo.

Requisitos: tr ≤ 8 s · ts ≤ 18 s · Mp ≤ 10% · erro ≤ 1 pp · MF ≥ 45° (preferencial) · 300 ≤ L_s ≤ 1.200.

Convenções (iguais para todos, em `src/controle_cpu/metricas.py`): tr de 10% a 90% e ts na faixa de 2% do
valor final, Mp em relação ao valor final, todos avaliados em [0, 45) s; erro em regime = 25 pp − valor final.
"Pico após 45 s" é o maior desvio da CPU medida em relação a 65%; "Recuperação" é o tempo, após 45 s, até a CPU
voltar em definitivo à faixa 65 ± 0,5%. MG = ∞ indica fase que nunca cruza −180°. "N/A": métrica não aplicável
porque a malha fechada é instável.

## Modelo linear, sem restrições

L_s máx é o limite **solicitado** pelo controlador (300 + u), que pode exceder 1.200 no modelo linear.

| Controlador | Ganhos | Estável? | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | MG | MF | L_s máx (req.) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P** | Kp = 20 req/pp | sim | 4,25 | 10,27 | 2,52 | 13,889 | ∞ | ∞° | 800 | −9,53 | não retorna | 9,444 | **não** |
| **PI** | Kp = 22 req/pp; Ki = 6,6 req/(pp·s) (Ti = 3,33 s) | sim | 5,66 | 14,41 | 3,30 | 0,000 | ∞ | 66,7° | 1069 | 8,00 | 7,53 | 0,000 | sim |
| **PD** | Kp = 12 req/pp; Td = 1,5 s; N = 1 (Tf = 1,5 s) | sim | 3,68 | 5,71 | 0,92 | 16,892 | ∞ | ∞° | 900 | −11,51 | não retorna | 11,486 | **não** |
| **PID** | Kp = 26 req/pp; Ki = 6,6 req/(pp·s); Kd = 2 req·s/pp; Tf = 0,5 s | sim | 5,61 | 8,69 | 0,28 | 0,000 | ∞ | 70,8° | 1089 | 8,00 | 7,45 | 0,000 | sim |

## Modelo com restrições de atuação

L_s máx é o limite **aplicado** após saturação em [300, 1.200] e arredondamento. MG e MF repetem os valores do
modelo linear contínuo, pois a margem não se define para o sistema saturado.

| Controlador | Ganhos | Estável? | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | MG | MF | L_s máx (req.) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P** | Kp = 20 req/pp | sim | 4,21 | 10,29 | 2,62 | 13,880 | ∞ | ∞° | 800 | −9,54 | não retorna | 9,440 | **não** |
| **PI** | Kp = 22 req/pp; Ki = 6,6 req/(pp·s) (Ti = 3,33 s) | sim | 5,60 | 14,90 | 3,92 | 0,000 | ∞ | 66,7° | 1074 | 8,00 | 7,46 | 0,000 | sim |
| **PD** | Kp = 12 req/pp; Td = 1,5 s; N = 1 (Tf = 1,5 s) | sim | 3,66 | 5,65 | 1,03 | 16,880 | ∞ | ∞° | 881 | −11,52 | não retorna | 11,480 | **não** |
| **PID** | Kp = 26 req/pp; Ki = 6,6 req/(pp·s); Kd = 2 req·s/pp; Tf = 0,5 s | sim | 5,53 | 8,46 | 0,78 | 0,000 | ∞ | 70,8° | 1093 | 8,00 | 7,33 | 0,000 | sim |

- **P**: P discreto com Ts = 0,1 s; L_s saturado em [300, 1.200] e arredondado para inteiro; sem integrador, logo sem windup. MG = ∞.
- **PI**: PI discreto com Ts = 0,1 s; L_s saturado em [300, 1.200] e arredondado para inteiro; integração condicional (anti-windup)
- **PD**: PD discreto com Ts = 0,1 s e derivada filtrada (Euler regressivo); L_s saturado em [300, 1.200] e arredondado para inteiro; sem integrador, logo sem windup. MF = ∞: |L(jω)| < 1 em toda frequência (sem cruzamento de 0 dB)
- **PID**: PID discreto, Ts = 0,1 s; derivada filtrada por Euler regressivo, integração condicional anti-windup; L_s saturado em [300, 1.200] e arredondado para inteiro.

## Polos de malha fechada

- **P**: −0,417 ± j0,356 s⁻¹
- **PI**: −0,279 ± j0,286; −0,276 s⁻¹
- **PD**: −0,583 ± j0,391; −0,333 s⁻¹
- **PID**: −1,980; −0,319 ± j0,322; −0,217 s⁻¹

## Como incluir um controlador

1. Simule com `controle_cpu.malha_fechada.simulate_linear` e `simulate_constrained` (ou função equivalente
   documentada), usando a grade `make_time_grid(ModelParameters())`.
2. Calcule as métricas com `controle_cpu.metricas.performance_summary` e as margens com
   `controle_cpu.metricas.stability_margins`.
3. Grave `resultados/<p|pd|pid>.json` com `controle_cpu.comparacao.salvar_resultado` (veja `resultados/pi.json`).
4. Rode `python -m controle_cpu.comparacao` e faça commit do JSON e desta tabela.
