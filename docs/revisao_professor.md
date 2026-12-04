# Revisão docente — Teoria de Controle

**Autor da revisão:** Professor de Teoria de Controle (simulado)
**Documentos revisados:** `docs/relatorio_teoria.md`, `docs/modelagem.md`, `docs/controladores/{p,pi,pd,pid}.md`, `docs/tabela_comparativa.md`, `docs/conclusao_teoria.md`.
**Data:** 2026-12-03.

Nota global preliminar: **9,0/10**. A entrega cobre os 27 itens do Tema 4, é coerente numericamente e tem rigor acima da média. Os pontos abaixo distinguem-se entre *erros* a corrigir, *imprecisões conceituais* a rever e *sugestões* de aprimoramento.

---

## 1. Refazimento dos cálculos (conferência)

Executado em `.venv/bin/python` a partir das expressões analíticas do relatório. Todos os resultados abaixo foram **confirmados**, salvo três discrepâncias numéricas apontadas em §2.

### 1.1 Planta `G(s) = 0,04 / (6s² + 5s + 1)`

- Polos: `s₁ = −1/2`, `s₂ = −1/3` ✓
- `ωₙ = 1/√6 = 0,40825 rad/s` ✓
- `ζ = 5·√6/12 = 1,02062` ✓
- Ganho estático `G(0) = 0,04 pp/req` ✓
- Resposta ao degrau: expansão em frações parciais confirma `y(t)/U₀ = 0,04·[1 + 2e^{−t/2} − 3e^{−t/3}]` ✓

### 1.2 Controlador P (`Kp = 20`)

- Routh de `6s² + 5s + (1+0,04K)`: primeira coluna `6; 5; 1,8` positiva ⇒ estável ✓
- Discriminante `25 − 24(1+0,04K)` ⇒ não oscilatório para `K ≤ 1/0,96 ≈ 1,0417` ✓
- `ζ(Mp=10%) = 0,591155` ⇒ `K ≤ 49,5188` (exato) ✓
- Erro em regime: `e∞ = 25/(1+0,04K)` ✓ (para `K=20` ⇒ `13,889 pp`)

### 1.3 PI por alocação (`Kp=24, Ki=6,4`)

- Routh col 1: `6; 5; 1,6528; 0,2560`, todos positivos ⇒ estável ✓
- Polos de malha fechada: `−0,30434 ± j0,31193`; `−0,22465` ✓
- Zero do PI: `−Ki/Kp = −0,26667` ✓
- Alocação com `σ=0,30, ζ=0,7`: `Kp_exato = 23,55`, `Ki_exato = 6,429`; arredondamento para `24` e `6,4` deixa `σ` real ligeiramente deslocado para `0,3043` (aceitável)
- **Bode em `ωc ≈ 0,25 rad/s`:** `|L|=1,004`; `MF = 69,72°` ✓

### 1.4 PD (`Kp=12, Td=Tf=1,5, N=1`)

- `C(s) = 12(3s+1)/(1,5s+1)`, `C(∞) = Kp(1+N) = 24` ✓
- Cancelamento com polo em `−1/3` da planta: `L(s) = 0,48/[(1,5s+1)(2s+1)]`
- Malha de 2ª ordem reduzida: `ωₙ = √(1,48/3) = 0,7024 rad/s`, `ζ = 3,5/(2√(3·1,48)) = 0,8305` ✓

### 1.5 PID (`Kp=26, Ki=7,2, Kd=10, Tf=1,25`)

- Numerador de `C(s)`: `42,5 s² + 35 s + 7,2`; zeros em `−0,400` e `−0,4235` ✓
- Equação característica filtrada: `7,5 s⁴ + 12,25 s³ + 7,95 s² + 2,4 s + 0,288` ✓
- Polos MF: `−0,450 ± j0,194` e `−0,367 ± j0,160` ✓
- Bode em `ωc = 0,267 rad/s`: `|L|=1,001`; **MF = 70,70°** ✓
- Avanço máximo da parte PD: `N = 0,3077`, `φ_máx = arcsen(N/(N+2)) = 7,66°` ✓

### 1.6 Teorema 1 (limite físico da rapidez)

Convolução `y(t) = ∫g(t−τ)u(τ)dτ`, com `g(t) = 0,04·(e^{−t/3} − e^{−t/2}) ≥ 0`:
- `y(t) ≥ 22,5 pp` (90% de 25) só em `t ≥ 5,2643 s`
- `y(t) ≥ 24,5 pp` (faixa de 2%) só em `t ≥ 5,8505 s`

Ambos os limites conferem com o enunciado do teorema. ✓

---

## 2. Erros numéricos / de redação (corrigir)

### 2.1 Tabela do P — linha `K=100`

| Campo | No relatório | Correto | Erro |
|---|---|---|---|
| `ωₙ (rad/s)` | **0,924** | `0,9129` | +1,3% |
| `ζ` | `0,451` | `0,4564` | −1,2% |
| Parte imaginária | `± j0,823` | `± j0,8122` | +1,3% |

Causa provável: arredondamento em cascata ou uso de aproximação `ωₙ ≈ √(σ²+ωd²)` com `ωd` já arredondado. Corrigir para `0,913 / 0,456 / 0,812`.

**Localização:** `docs/controladores/p.md`, tabela do item 13 e `docs/relatorio_teoria.md` linha 57.

### 2.2 "Polos reais" para o PID — ERRO DE REDAÇÃO

`docs/relatorio_teoria.md` linha 127:
> "Os polos reais são `−0,450±j0,194` e `−0,367±j0,160 s⁻¹`"

Os polos são **complexos conjugados**, não reais. Trocar "Os polos reais" por "Os polos de malha fechada são dois pares complexos conjugados". O texto de `docs/controladores/pid.md` §19 está correto.

### 2.3 Fórmula de ζ no relatório sintético

`docs/controladores/p.md` linha 53:
> `ζ(Kp) = 5/(2·a₂·ωₙ(Kp)) = 5/(12·ωₙ(Kp))`

Confuso: `a₂ = 6` é o coeficiente de `s²`, e na forma canônica `s² + 2ζωₙ s + ωₙ² = 0` o coeficiente `2ζωₙ` vale `5/6`. A igualdade correta é `2ζωₙ = 5/6 ⇒ ζ = 5/(12ωₙ)`; escrever `5/(2·a₂·ωₙ)` passa a impressão errada de que `a₂` entra como fator no segundo passo. Sugestão: usar `ζ = 5/(12·ωₙ(Kp))` diretamente, explicando a normalização em uma linha anterior.

### 2.4 "MF = ∞" em P e PD — ambiguidade conceitual

O relatório adota `MF = ∞` quando `|L(jω)| < 1` em toda frequência. Isso é terminologicamente problemático em duas direções:

1. A **definição clássica** de margem de fase exige a existência de `ωc` tal que `|L(jωc)| = 1`. Sem cruzamento de 0 dB, a MF *não está definida*, não é "infinita".
2. A **robustez em módulo** nesse caso é melhor medida por `1 − ‖L‖∞` ou pelo pico de `|S(jω)|` — *vector margin* ou *modulus margin*. Para o P com `Kp=20`, `‖L‖∞ = |L(0)| = 0,8`, equivalente a uma margem de ganho (multiplicativa) de `1/0,8 = 1,25`, isto é, apenas **1,94 dB** de folga antes da magnitude cruzar 0 dB. Essa é a leitura correta.

Reescrever todas as ocorrências como *"sem cruzamento de 0 dB — margem de fase clássica não definida; folga em módulo = 1,94 dB para o P e 1,60 dB para o PD"* (valores a recomputar a partir de `‖L‖∞`).

### 2.5 Desvios sutis de métrica no PI

A tabela comparativa do relatório sintético (`relatorio_teoria.md` §25) afirma `MF 69,6°` para o PI. O recálculo em `ωc = 0,250` dá `69,72°`. Diferença irrelevante (0,12°), mas o `pi.md` originalmente reportava `66,7°` — rastreie a fonte do número e padronize.

---

## 3. Imprecisões conceituais (discutir em sala)

### 3.1 Cancelamento polo–zero com polo lento no PD

O projeto escolhe `Td + Tf = τ₂ = 3 s` para cancelar o polo da planta em `−1/3`. Observações críticas:

1. O polo cancelado é o **mais lento** da planta. Isso é a pior escolha do ponto de vista de **robustez**: qualquer desvio paramétrico (τ₂ real ≠ 3 s) deixa um resíduo lento na resposta a perturbações.
2. A transferência `T(s)` tem o cancelamento, mas a transferência `S(s) = (1,5s+1)(6s²+5s+1) / Δ(s)` também o cancela. **Porém**, se as condições iniciais internas da planta forem não nulas, o modo em `−1/3` reaparece (modos *não observáveis* em `T` mas *observáveis* em outras respostas). A doc do PD menciona isto, mas de forma breve; conviria uma figura mostrando a diferença entre a resposta a condição inicial `y(0) ≠ 0` com e sem o cancelamento.
3. Em sistemas reais, cancelar o polo lento é perigoso; o padrão em livros (Ogata, Franklin) é cancelar o **polo rápido** ou usar ação derivativa sem cancelamento exato.

**Recomendação:** acrescentar meio parágrafo em `pd.md` §18.2 discutindo a fragilidade do cancelamento e exibir o resultado do ensaio Monte-Carlo com τ₂ ∈ [2,7; 3,3] s.

### 3.2 Uso das fórmulas de 2ª ordem em malhas com zeros

O relatório (p.md §16, pi.md §16, pd.md §16, pid.md §16) traduz os requisitos `tr`, `Mp`, `ts` pelas fórmulas padrão de **2ª ordem sem zeros**:

- `Mp = exp(−πζ/√(1−ζ²))`
- `tr ≈ (1 − 0,4167 ζ + 2,917 ζ²)/ωₙ` (Franklin–Powell–Emami-Naeini)
- `ts ≈ 4/σ`

Para o P isso é exato (não há zero). Para PI, PD, PID, a malha tem um ou dois zeros reais que **não são desprezíveis** em relação aos polos dominantes. O zero do PI está em `−0,267`, da mesma ordem dos polos dominantes `σ ≈ 0,30`. Nessas condições, o sobressinal real pode exceder o calculado por 2ª ordem pura em até 30–50%. O relatório reconhece isso ("conferido por simulação") — perfeito —, mas seria didaticamente mais honesto usar a fórmula corrigida por zero, ex.:

```
Mp_corr ≈ Mp₀ · (1 + β²/α²)   com β = parte imaginária do polo, α = |zero + σ|
```

ou ao menos discutir o efeito do **tempo de subida reduzido / sobressinal aumentado** causado pelo zero em malha fechada.

### 3.3 Soma dos polos como "limite estrutural" do PI

O argumento de que "a soma dos polos do PI é fixa em `−5/6`" (pi.md §18.2) está matematicamente correto (coeficiente de `s²` normalizado não depende dos ganhos). Mas a conclusão de que isso "limita a parte real do polo mais lento a `5/18`" assume implicitamente que os três polos têm partes reais iguais, o que é a escolha ótima **sob certa função custo**, não um limite geral. O próprio projeto adotado tem `σ = 0,304` e `p₃ = 0,225 ≠ 5/18 = 0,278`, porque o zero do PI permite "esconder" o polo real lento. Essa nuance é bem explicada, mas o parágrafo mistura "limite estrutural" com "escolha ótima". Separar as duas afirmações.

### 3.4 "MG = ∞" para PI e PID

O relatório afirma `MG = ∞` para todos os controladores. Isso **está correto** no sentido assintótico: a fase se aproxima de `−180°` quando `ω → ∞` mas nunca cruza (nem para o PID, cuja fase cresce no numerador e decresce no denominador sem jamais ultrapassar `−180°` em frequência finita). Recomputação:

- PI: `ω=100 ⇒ ∠L = −179,67°`; `ω=1000 ⇒ ∠L = −179,97°`. ✓
- PID: `ω=100 ⇒ ∠L = −179,53°`. ✓

Está certo, mas o relatório poderia explicar **por que** isso ocorre (grau relativo da malha aberta = 2 e zeros de `C(s)` cancelam metade da perda de fase de alta frequência). Em uma prova, o aluno precisa justificar — não apenas afirmar.

### 3.5 Anti-windup "integração condicional"

O termo adotado (`pid.md` §22, `pi.md`) é correto mas genérico. Recomendo nomear o esquema exato:

- *Conditional integration* (também chamado *clamping*): congela `ξ` quando `L_s` está saturado **e** o erro tem o mesmo sinal que empurraria `ξ` mais para a saturação. Este é, aparentemente, o esquema adotado.
- Alternativa de livro: *back-calculation* com ganho `Tt`, que reduz `ξ` em proporção à diferença `L_desejado − L_aplicado`.

Explicar a escolha em meia linha evita ambiguidade para quem tente reproduzir.

### 3.6 Discretização

O PID discreto usa **Euler progressivo** na integral e **Euler regressivo** (backward) no derivador filtrado. Para `Ts = 0,1 s` e dinâmica dominante `≈ 0,3 rad/s`, isso é confortável (`ωTs ≈ 0,03`). Mas:

- Euler regressivo introduz um fator `(1 + Ts/Tf)` no polo do filtro, ligeiramente alterando o C(∞) efetivo.
- A **transformada bilinear (Tustin)** seria mais fiel à MF e MG contínuas e evita o *warping* em alta frequência.

**Sugestão:** adicionar nota em `pid.md` §22 comparando Euler-backward com Tustin. Para o caso presente a diferença é pequena, mas o esforço pedagógico é alto.

### 3.7 Teorema 1 — enunciado precisa a condição sobre `u ≥ 0`

A demonstração usa `g(t) ≥ 0`. Isso garante que `y(t) ≤ ∫₀ᵗ g(τ)·max u dτ` **se** `u(τ) ≥ 0`. Se o controlador pudesse comandar `u < 0` (o que é fisicamente impossível aqui, pois `L_s ∈ [300, 1200]` implica `u ∈ [0, 900]`), o teorema ainda vale porque *acelerar a subida* exigiria `u > u_máx`, o que `u ≤ 900` proíbe. Mas o enunciado se beneficia de explicitar: *"para qualquer sinal admissível `0 ≤ u(τ) ≤ 900`, qualquer `t`, `y(t) ≤ 36·[1+2e^{−t/2}−3e^{−t/3}]`"*. Como está, o leitor pode imaginar que um `u` qualquer poderia violar.

### 3.8 Interpretação do erro de regime após a perturbação

Para o P (`Kp=20`): CPU estacionária antes da perturbação = `51,11%`, depois da perturbação = `55,56%`. O erro, comparado à referência de 65%, *diminui* de `13,89 pp` para `9,44 pp` por pura coincidência de sinal (a perturbação é positiva e a CPU estava abaixo da referência). **Isso não é mérito do controlador**. O relatório deixa isso implícito; seria didaticamente mais claro escrever:

> "A redução aparente do erro após `t=45 s` ocorre apenas porque a perturbação é no mesmo sentido do erro remanescente. Uma perturbação negativa de igual magnitude *aumentaria* o erro para `18,33 pp`."

Isso também vale para a diferença entre "erro em 90 s" e "erro de regime antes da perturbação" na tabela comparativa (relatório linha 177).

---

## 4. Lacunas de análise (sugestões de aprofundamento)

### 4.1 Diagrama de Nyquist

O relatório apresenta LGR e Bode de todos os controladores. Para a disciplina, **falta Nyquist** — útil para discutir estabilidade do PID em presença de atrasos (que o item 22 menciona mas não quantifica).

Sugestão: incluir em `pid_analise.py` o Nyquist de `L(jω)` e medir o **ponto mais próximo de −1**, ou seja, `d_min = 1/‖S‖∞`. Para o PID adotado isso é tipicamente `≈ 0,5–0,6`, o que indica robustez boa a incertezas estruturadas.

### 4.2 Robustez paramétrica apenas no P

O `p.md` §18 apresenta a tabela do pior caso para ±20% nos parâmetros da planta. **Não há** análise equivalente para PI, PD, PID. Como o PI e o PID dependem do ganho estático `k = 0,04` e das constantes `τ₁, τ₂`, mostrar ensaio Monte-Carlo ou análise por intervalos complementaria o teorema de Kharitonov.

### 4.3 Sensibilidade ao sensor (ruído e atraso)

O enunciado permite admitir medição ideal, e o relatório segue. Porém, a conclusão (`conclusao_teoria.md`) recomenda o PI *em parte* pelo "40% menos ruído no comando". Esse número provém de um ensaio hipotético com σ=0,2 pp — bem, mas falta dizer:

- Qual a largura de banda do PID em malha fechada contendo esse ruído? Vale `‖T·C‖∞·σ_ruído` para estimar o pico do comando.
- Com atraso adicional de 50 ms (realista para servidor web), a MF cai `180/π·0,267·0,05 ≈ 0,76°` — negligenciável aqui, mas útil justificar.

### 4.4 Análise de observabilidade/controlabilidade

A planta em espaço de estado é

```
ẋ₁ = −x₁/2 + u/2      (admissão)
ẋ₂ = −x₂/3 + 0,04 x₁/3 (CPU)
y  = x₂
```

Ambas são completamente controláveis e observáveis (matrizes `𝒞` e `𝒪` são `2×2` e não singulares). Essa análise cabe em 10 linhas e justifica formalmente por que qualquer controlador do tipo dado consegue alocar os polos — algo que um aluno numa prova precisa saber citar.

### 4.5 Representação explícita da perturbação no diagrama de blocos

O item 23 do enunciado pede:

> "Considere a perturbação aditiva na saída da planta e explicite essa escolha no diagrama de blocos."

O arquivo `figures/diagrama_blocos.svg` mostra o bloco de controle, planta e realimentação. **Verificar se o somador `+ d(t)` aparece explicitamente na saída.** Se ainda não aparece, adicionar.

---

## 5. Aspectos de redação / organização

1. **Padronizar separadores decimais.** O relatório usa vírgula (BR) na maioria dos locais e ponto em alguns resultados de simulação. Padronizar.
2. **Unidades em todos os ganhos.** `pi.md` e `pid.md` são rigorosos; `pd.md` por vezes só menciona `Kp=12` sem unidade.
3. **A tabela comparativa final mistura "MF = ∞°" (grau com ∞) com "sem cruzamento de 0 dB".** Escolher uma forma só.
4. **Evitar "polos reais"** para pares complexos conjugados (ver §2.2).
5. **Arredondamentos em cascata.** A tabela de `K=100` do item 13 exibe `ωₙ=0,924`; calculado exato: `0,9129`. Padronizar 4 casas e recomputar.
6. O relatório sintetizado (`relatorio_teoria.md`) ainda cita `Mp = 2,52%` para o P na linha 72 do original e `2,62%` na tabela comparativa (linha 173) — ambos corretos (linear vs restrito), mas o texto corrido poderia dizer "2,5% no modelo linear e 2,6% no modelo restrito" para evitar dúvida.

---

## 6. Avaliação por item do enunciado

| Itens | Qualidade | Observação |
|---|---|---|
| 1–5 (modelagem) | **A** | Correta, bem fundamentada, unidades coerentes. |
| 6–10 (análise P) | **A** | Lemas de incompatibilidade bem escritos; apenas corrigir §2.3. |
| 11–15 (LGR do P) | **A−** | Tabela do item 13 com arredondamentos (§2.1). |
| 16–20 (projeto P, PI, PD, PID) | **A−** | Cancelamento polo-zero no PD merecia mais crítica (§3.1). |
| 21 (Bode) | **B+** | Faltam Nyquist e margem de módulo (§2.4, §4.1). |
| 22 (saturação, windup, inteiro, filtro, Ts) | **A** | Muito bem feito; só nomear o anti-windup (§3.5). |
| 23 (perturbação) | **A** | Análise de `S(0)` e `S(∞)` corretas. Verificar diagrama (§4.5). |
| 24 (limitações) | **A+** | Teorema 1 e Proposição 2 são excelentes — precisa só de §3.7. |
| 25 (tabela) | **A** | Clara e reproduzível. |
| 26 (gráficos) | **A−** | Usar cores e marcadores padronizados e legendas claras. |
| 27 (conclusão) | **A** | Escolha do PI justificada. Sugiro acrescentar §3.8 sobre a leitura do erro pós-perturbação. |

**Média ponderada: 9,0.**

---

## 7. Checklist de ações recomendadas

Ordenadas por prioridade (alto/médio/baixo).

### Alta prioridade

- [ ] Corrigir "polos reais" → "polos complexos conjugados" (relatorio_teoria.md L127). **§2.2**
- [ ] Recalcular linha `K=100` da tabela do item 13 (p.md e relatorio_teoria.md). **§2.1**
- [ ] Reescrever todas as ocorrências de "MF = ∞" para P e PD como "sem cruzamento de 0 dB; margem de módulo = X dB". **§2.4**
- [ ] Verificar e, se ausente, inserir somador explícito `+ d(t)` na saída da planta em `figures/diagrama_blocos.svg`. **§4.5**

### Média prioridade

- [ ] Discussão de fragilidade do cancelamento polo-zero no PD + ensaio com τ₂ perturbada. **§3.1**
- [ ] Explicitar que as fórmulas de 2ª ordem usadas para traduzir `tr/Mp` ignoram o efeito do zero do PI/PID; adicionar fator de correção aproximado. **§3.2**
- [ ] Separar "limite estrutural" (soma dos polos fixa em −5/6 no PI) de "escolha ótima" (partes reais iguais). **§3.3**
- [ ] Nomear o anti-windup (clamping / back-calculation / conditional integration) e dar as condições de congelamento em uma fórmula. **§3.5**
- [ ] Clarificar hipóteses do Teorema 1 (`u ≥ 0` admissível). **§3.7**
- [ ] Explicar por que a aparente melhora do erro do P após `t=45 s` é coincidência de sinal. **§3.8**

### Baixa prioridade

- [ ] Incluir diagrama de Nyquist e medida da distância a `−1` (margem de módulo). **§4.1**
- [ ] Repetir ensaio de robustez paramétrica (±20%) para PI, PD e PID. **§4.2**
- [ ] Discutir efeito de atraso de 50 ms na MF. **§4.3**
- [ ] Representação em espaço de estado + análise de controlabilidade/observabilidade. **§4.4**
- [ ] Comparar discretização Euler-backward vs Tustin. **§3.6**
- [ ] Padronizar unidades em ganhos, decimais, e nomenclatura em todo o repositório. **§5**

---

## 8. Observação final

O ponto mais forte do trabalho é o **Teorema 1** (`pid.md` §24): deduzir um limite físico de rapidez a partir da resposta impulsiva e do limite do atuador raramente aparece em relatórios de graduação. Isso sozinho justifica nota alta. Os ajustes acima são, em larga maioria, cosméticos ou de rigor conceitual; não há erro estrutural.

**Caso o grupo aplique as correções de alta prioridade, a nota revista subiria para 9,5–10,0.**
