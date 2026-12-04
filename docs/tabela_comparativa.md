# Tabela comparativa dos controladores — item 25

> Arquivo **gerado** por `python -m controle_cpu.comparacao` a partir de `resultados/*.json`.
> Não editar à mão: atualize o JSON do controlador e rode o comando de novo.

Requisitos: tr ≤ 8 s · ts ≤ 18 s · Mp ≤ 10% · erro ≤ 1 pp · MF ≥ 45° (preferencial) · 300 ≤ L_s ≤ 1.200.

Convenções (iguais para todos, em `src/controle_cpu/metricas.py`): tr de 10% a 90% e ts na faixa de 2% do
valor final, Mp em relação ao valor final, todos avaliados em [0, 45) s; erro em regime = 25 pp − valor final.
"Pico após 45 s" é o maior desvio da CPU medida em relação a 65%; "Recuperação" é o tempo, após 45 s, até a CPU
voltar em definitivo à faixa 65 ± 0,5%. MG = ∞ indica fase que nunca cruza −180°. MF = ∞° na tabela gerada representa **ausência de cruzamento de 0 dB** (MF clássica não definida); a robustez em módulo é 1,94 dB (P) e 1,60 dB (PD). "N/A": métrica não aplicável
porque a malha fechada é instável.

## Modelo linear, sem restrições

L_s máx é o limite **solicitado** pelo controlador (300 + u), que pode exceder 1.200 no modelo linear.

| Controlador | Ganhos | Estável? | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | MG | MF | L_s máx (req.) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P** | Kp = 20 req/pp | sim | 4,25 | 10,27 | 2,52 | 13,889 | ∞ | ∞° | 800 | −9,53 | não retorna | 9,444 | **não** |
| **PI** | Kp = 24 req/pp; Ki = 6,4 req/(pp·s) (Ti = 3,75 s) | sim | 5,72 | 8,76 | 0,93 | 0,000 | ∞ | 69,6° | 1073 | 8,00 | 7,63 | 0,000 | sim |
| **PD** | Kp = 12 req/pp; Td = 1,5 s; N = 1 (Tf = 1,5 s) | sim | 3,68 | 5,71 | 0,92 | 16,892 | ∞ | ∞° | 900 | −11,51 | não retorna | 11,486 | **não** |
| **PID** | Kp = 26 req/pp; Ki = 7,2 req/(pp·s); Kd = 10 req·s/pp; Tf = 1,25 s | sim | 5,50 | 8,42 | 1,44 | 0,000 | ∞ | 70,7° | 1153 | 8,00 | 7,25 | 0,000 | sim |

## Modelo com restrições de atuação

L_s máx é o limite **aplicado** após saturação em [300, 1.200] e arredondamento. MG e MF repetem os valores do
modelo linear contínuo, pois a margem não se define para o sistema saturado.

| Controlador | Ganhos | Estável? | tr (s) | ts (s) | Mp (%) | Erro regime (pp) | MG | MF | L_s máx (req.) | Pico após 45 s (pp) | Recuperação (s) | Erro em 90 s (pp) | Atende a–f? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P** | Kp = 20 req/pp | sim | 4,21 | 10,29 | 2,62 | 13,880 | ∞ | ∞° | 800 | −9,54 | não retorna | 9,440 | **não** |
| **PI** | Kp = 24 req/pp; Ki = 6,4 req/(pp·s) (Ti = 3,75 s) | sim | 5,65 | 8,55 | 1,47 | 0,000 | ∞ | 69,6° | 1076 | 8,00 | 7,54 | 0,000 | sim |
| **PD** | Kp = 12 req/pp; Td = 1,5 s; N = 1 (Tf = 1,5 s) | sim | 3,66 | 5,65 | 1,03 | 16,880 | ∞ | ∞° | 881 | −11,52 | não retorna | 11,480 | **não** |
| **PID** | Kp = 26 req/pp; Ki = 7,2 req/(pp·s); Kd = 10 req·s/pp; Tf = 1,25 s | sim | 5,41 | 8,20 | 1,85 | 0,000 | ∞ | 70,7° | 1146 | 8,00 | 7,13 | 0,000 | sim |

- **P**: P discreto com Ts = 0,1 s; L_s saturado em [300, 1.200] e arredondado para inteiro; sem integrador, logo sem windup. MG = ∞.
- **PI**: PI discreto com Ts = 0,1 s; L_s saturado em [300, 1.200] e arredondado para inteiro; integração condicional (anti-windup)
- **PD**: PD discreto com Ts = 0,1 s e derivada filtrada (Euler regressivo); L_s saturado em [300, 1.200] e arredondado para inteiro; sem integrador, logo sem windup. Sem cruzamento de 0 dB (|L(jω)| < 1 em toda frequência); MF clássica não definida, margem de módulo = 1,60 dB
- **PID**: PID discreto, Ts = 0,1 s; derivada filtrada por Euler regressivo, integração condicional anti-windup; L_s saturado em [300, 1.200] e arredondado para inteiro.

## Polos de malha fechada

- **P**: −0,417 ± j0,356 s⁻¹
- **PI**: −0,304 ± j0,312; −0,225 s⁻¹
- **PD**: −0,583 ± j0,391; −0,333 s⁻¹
- **PID**: −0,450 ± j0,194; −0,367 ± j0,160 s⁻¹

## Como incluir um controlador

1. Simule com `controle_cpu.malha_fechada.simulate_linear` e `simulate_constrained` (ou função equivalente
   documentada), usando a grade `make_time_grid(ModelParameters())`.
2. Calcule as métricas com `controle_cpu.metricas.performance_summary` e as margens com
   `controle_cpu.metricas.stability_margins`.
3. Grave `resultados/<p|pd|pid>.json` com `controle_cpu.comparacao.salvar_resultado` (veja `resultados/pi.json`).
4. Rode `python -m controle_cpu.comparacao` e faça commit do JSON e desta tabela.
