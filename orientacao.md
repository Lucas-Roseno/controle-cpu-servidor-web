# CLAUDE.md — Trabalho Final de Teoria de Controle (Tema 4)

Guia passo a passo para reproduzir ou estender o relatório do **Tema 4 — Modelagem e Controle da Utilização de CPU em um Servidor Web**, com foco em controlador proporcional (itens 6 a 24). Aplicável, com adaptações, aos demais controladores (PI, PD, PID) e aos demais temas do enunciado.

## 1. Entendimento do enunciado

1. Ler o PDF do enunciado e identificar o tema atribuído (aqui: Tema 4).
2. Extrair do texto, em uma única tabela de parâmetros:
   - Variáveis físicas e seus pontos nominais (ex.: 40 % de CPU, 300 requisições).
   - Constantes de tempo das dinâmicas em cascata (τ₁ = 2 s, τ₂ = 3 s).
   - Ganho estático incremental (Kp = 0,04 pp/requisição).
   - Degrau de referência (40 % → 65 %, Δr = 25 pp).
   - Perturbação (amplitude, instante de aplicação, duração).
   - Limites físicos do atuador (concorrência ∈ [300, 1.200], u ∈ [0, 900]).
3. Identificar os requisitos de desempenho do item 16 (tr, ts, Mp, e_ss, MF, saturação).

## 2. Modelagem — função de transferência da planta

Combine as duas dinâmicas de primeira ordem em cascata:

```latex
G(s) = \frac{Y(s)}{U(s)} = \frac{K_p}{(\tau_1 s + 1)(\tau_2 s + 1)} = \frac{0{,}04}{6 s^{2} + 5 s + 1}.
```

- Polos de malha aberta: −1/τ₁ e −1/τ₂.
- Zeros finitos: nenhum.
- Tipo do sistema: 0 (ganho estático finito ⇒ erro em regime não nulo com P).

## 3. Preparação do ambiente de simulação

1. Instalar dependências (Python 3, Ubuntu):
   ```bash
   pip install --user numpy matplotlib control
   ```
2. Criar um único arquivo de simulação por responsabilidade (`sim_tema4.py`) seguindo a preferência de **um arquivo por responsabilidade**.
3. Organizar as figuras em `./figs/` com nomes padronizados (`itemNN_descricao.png`).

## 4. Análise com realimentação proporcional (itens 6 a 15)

### Item 6 — Malha fechada e equação característica
```latex
T(s) = \frac{K G(s)}{1 + K G(s)}, \qquad \Delta(s) = 6 s^{2} + 5 s + (1 + 0{,}04 K) = 0.
```

### Item 7 — Routh-Hurwitz
Para 2ª ordem basta todos os coeficientes positivos: **K > −25**. Faixa prática: K > 0.

### Item 8 — Resposta não oscilatória
Discriminante ≥ 0 ⇒ K ≤ 1/0,96 ≈ **1,0417**.

### Item 9 — Influência de K
Normalize por a₂ e identifique:
```latex
\omega_n(K) = \sqrt{(1 + 0{,}04 K)/6}, \qquad \zeta(K) = \frac{5}{12 \omega_n(K)}.
```

Gere gráficos ωₙ(K) e ζ(K) com linhas de referência em K = 1,0417 e ζ = 0,591.

### Item 10 — Limitações do P
- Erro em regime: e_ss = Δr / (1 + Kp K).
- Rejeição de perturbação na saída: S(0) = 1 / (1 + Kp K).
- Nenhum valor finito de K zera e_ss ou rejeita perturbações constantes.

### Itens 11 a 14 — LGR e polos para vários K
- Trace o LGR com `control.root_locus(G)`.
- Calcule o ponto de separação: dK/ds = 0 ⇒ s = −5/12.
- Monte uma tabela com K ∈ {0,5; 1,0417; 5; 20; 100; 600}, polos, ωₙ, ζ, regime e e_ss.
- Observação crítica: parte real dos polos permanece em −5/12 para K > 1,0417.

### Item 15 — Impossibilidade do ajuste exclusivo
Mostre que Mp ≤ 10 % exige K ≤ 49,58 **e** e_ss ≤ 1 pp exige K ≥ 600 — faixas disjuntas.

## 5. Projeto do controlador P (itens 16 a 24)

### Item 16 — Requisitos
Sintetize em uma tabela os requisitos, indicando para cada um se é atingível com P.

### Item 17 — Funções de transferência
```latex
C(s) = K_P, \qquad T(s) = \frac{0{,}04 K_P}{6 s^{2} + 5 s + (1 + 0{,}04 K_P)}.
```

### Item 18 — Escolha dos ganhos
Analisar três cenários representativos:
- **K_P = 20** (conservador — prioriza amortecimento e viabilidade do atuador).
- **K_P = 49** (limite de Mp = 10 %, obtido de ζ = 0,591).
- **K_P = 600** (limite de e_ss = 1 pp, obtido de 25/(1 + 0,04 K_P) = 1).

### Item 19 — LGR compensado
Mesmo LGR do item 11, parametrizado por K_P. Marcar os três pares de polos projetados.

### Item 20 — Resposta ao degrau
```python
T = ct.feedback(Kp * G, 1)
t = np.linspace(0, 60, 6001)
_, y = ct.forced_response(T, t, U=25 * np.ones_like(t))
info = ct.step_info(T * 25, T=t)   # tr, ts, Mp, y_inf
```

Montar tabela com tr, ts, Mp, valor final e e_ss para cada K_P.

### Item 21 — Bode e margens
```python
gm, pm, wg, wp = ct.margin(Kp * G)
```

Fase nunca atinge −180° em frequência finita ⇒ **GM = ∞** para todo K_P > 0. Reportar apenas a margem de fase.

### Item 22 — Esforço de controle
```python
S = ct.feedback(1.0, Kp * G)        # erro/referência
_, e_t = ct.forced_response(S, t, U=25 * np.ones_like(t))
u_t = Kp * e_t                       # incremento solicitado
```

Verificar `u_t.max() ≤ 900` (equivalente a limite ≤ 1.200). Apenas K_P = 20 cumpre.

### Item 23 — Rejeição de perturbação
Perturbação aditiva na saída: y_d = S(s) · d(t). Para d₀ = 8 pp:
```latex
y_{d,\infty} = \frac{d_0}{1 + 0{,}04 K_P}.
```

Tabela com desvios em regime para os três K_P.

### Item 24 — Limitações matemáticas
Formalizar com Lema 1 (sobressinal ⇒ K_P ≤ 49,58), Lema 2 (erro ⇒ K_P ≥ 600) e Teorema de incompatibilidade. Indicar métricas não aplicáveis (GM = ∞).

## 6. Produção do relatório

1. Confirmar a numeração e o enunciado exato de cada item antes de redigir.
2. Preservar o estilo acadêmico em português, fórmulas em blocos LaTeX isolados (nunca inline `$…$` no editor de Docs do Claude).
3. Cada item deve conter: deducção analítica → expressão final → interpretação física → validação numérica (quando aplicável) → figura ou tabela.
4. Todas as figuras devem ter rótulos de eixos com unidades e legendas identificando cada K_P.
5. Centralizar as decisões de projeto na conclusão do item 24 (compromisso recomendado: K_P ≈ 20).

## 7. Validação final

- Reexecutar `sim_tema4.py` e conferir que todos os valores da tabela de desempenho batem com os citados no texto.
- Verificar consistência entre itens correlatos (8 ↔ 12, 15 ↔ 24, 22 ↔ limites do enunciado).
- Confirmar que nenhum requisito foi omitido do item 16.

## 8. Extensão para PI, PD e PID

Para cada controlador adicional:
1. Repetir os itens 17 a 23 com a nova C(s).
2. Para PI: usar relações entre zero do PI e polo dominante da planta.
3. Para PD: aplicar critério de polos desejados a partir de ζ e ωₙ alvo.
4. Para PID: alocação de polos por comparação com polinômio de 3ª ordem desejado; considerar filtro na ação derivativa e anti-windup na ação integral.
5. Consolidar tudo nos itens 25 a 27 (tabela comparativa, gráficos sobrepostos, análise crítica).

## 9. Entrega

- Relatório como documento colaborativo (Doc) no claude.ai.
- Código-fonte da simulação (`sim_tema4.py`) e figuras em `./figs/` versionados juntos.
- Exportar o doc em PDF para submissão final.