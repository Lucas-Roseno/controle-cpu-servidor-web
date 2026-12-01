---
title: "Modelagem e controle da utilização de CPU em um servidor web"
subtitle: "Tema 4 — Relatório técnico da disciplina Teoria de Controle"
author:
  - "Lucas — modelagem e integração"
  - "João Marcelo — análise proporcional e P"
  - "Ahmed — PI e comparação numérica"
  - "Luís Fernando — PD e gráficos comparativos"
  - "Arthur Santana — responsabilidade atribuída: PID e conclusão"
date: "30 de novembro de 2026"
lang: pt-BR
geometry: margin=2cm
fontsize: 10pt
---

# Escopo e hipóteses

Este relatório atende ao Tema 4 da disciplina **Teoria de Controle**, itens 1 a 27 do [enunciado preservado](enunciados/Tema_4_Modelagem_e_Controle_CPU.txt). A seção PID e a conclusão foram preparadas a pedido de Lucas para completar a responsabilidade atribuída a Arthur Santana. A interface animada do trabalho de Laboratório é outra entrega. Os números da planta são **hipotéticos** e não são medições de um servidor. A medição de CPU é ideal, sem atraso ou ruído; a dinâmica linear é local e a CPU não é saturada no modelo linear.

O servidor opera nominalmente com 300 requisições concorrentes e 40% de CPU. A referência passa para 65% (`r=25` pontos percentuais, pp). O limite de concorrência solicitado é de 300 a 1.200 requisições, portanto o comando incremental aplicado satisfaz `0 ≤ u ≤ 900`. A perturbação de carga é um degrau de `+8 pp` **somado à saída da planta** em `t=45 s`; a simulação termina em 90 s.

# 1–5. Modelo físico e função de transferência

O diagrama identifica referência, controlador, admissão, resposta da CPU, sensor ideal e perturbação externa:

![Diagrama de blocos da malha de controle.](../figures/diagrama_blocos.png){width=88%}

Definimos `u` como incremento solicitado do limite (requisições), `x` como incremento admitido (requisições), `y` como variação da CPU causada pela planta (pp), `d` como perturbação (pp) e `z=y+d` como variação medida (pp). A CPU absoluta é `40+z` em %. As equações das duas etapas são

$$2\dot x+x=u,\qquad 3\dot y+y=0{,}04x.$$

Eliminando `x`, resulta

$$6\ddot y+5\dot y+y=0{,}04u,$$

sem colocar `d` dentro da planta. Com condições iniciais incrementais nulas,

$$G(s)=\frac{Y(s)}{U(s)}=\frac{0{,}04}{(2s+1)(3s+1)}=\frac{0{,}04}{6s^2+5s+1}.$$

Os polos são `−0,5` e `−0,3333 s⁻¹`, não há zeros finitos, a frequência natural é `1/√6 ≈ 0,4082 rad/s` e o amortecimento é `5/(2√6) ≈ 1,0206`. O degrau da planta é estável, superamortecido e não oscilatório. Para um comando constante `U₀`, `y(t)=0,04U₀[1+2e^(−t/2)−3e^(−t/3)]`; o valor final é `0,04U₀`. Em malha aberta, `U₀=625` levaria a 65% antes da perturbação e 73% depois. A dedução e as unidades estão em `docs/modelagem.md`.

# 6–15. Malha proporcional e limites estruturais

Com `C(s)=K`, a transferência da referência à medição é

$$T_P(s)=\frac{0{,}04K}{6s^2+5s+1+0{,}04K},\qquad
\Delta_P(s)=6s^2+5s+1+0{,}04K.$$

A primeira coluna de Routh é `6, 5, 1+0,04K`. A malha é assintoticamente estável para `K>−25`, portanto para todo ganho físico `K>0`. O discriminante `1−0,96K` mostra resposta não oscilatória para `0<K≤1,0417`. Acima disso, os polos são conjugados com parte real fixa em `−5/12 s⁻¹`; aumentar `K` eleva a frequência natural e reduz o amortecimento. O LGR parte dos polos da planta `−1/2` e `−1/3`, une-se em `−5/12` e segue por assíntotas verticais. A análise usa ganhos positivos `0,5`, `1,0417`, `5`, `20`, `100` e `600`, com polos e erros em `docs/controladores/p.md`.

![LGR do sistema proporcional.](../figures/p/lgr_p.png){width=72%}

![Bode da malha aberta proporcional.](../figures/p/bode_p.png){width=68%}

Para a referência de 25 pp, o erro estacionário é `25/(1+0,04K)`; a parte permanente de uma perturbação de 8 pp é `8/(1+0,04K)`. Um `K` finito não elimina nenhum deles. Sobressinal de até 10% requer `K≤49,52` aproximadamente, enquanto erro de até 1 pp exige `K≥600`. As faixas não se intersectam: o ajuste apenas proporcional não satisfaz simultaneamente precisão e sobressinal. O controlador P adotado usa `K=20`, respeita o limite, mas deixa erro de `13,89 pp` no modelo linear.

# 16–24. Projeto dos controladores

As metas comuns são subida 10–90% `≤8 s`, acomodação em 2% `≤18 s`, sobressinal `≤10%`, erro de referência `≤1 pp`, margem de fase **preferencial** `≥45°` e limite solicitado entre 300 e 1.200 requisições. As métricas de transitório são calculadas antes da perturbação e em relação ao valor final da própria malha; o erro em regime é sempre comparado à referência de 65%. A margem é do sistema linear contínuo. Para cada controlador há simulação linear irrestrita e simulação discreta com saturação e limite inteiro.

## P

`C_P(s)=20 req/pp` produz polos `−0,417±j0,356 s⁻¹`; a malha é estável. No cenário discreto, subida `4,21 s`, acomodação `10,29 s` e sobressinal `2,62%` parecem bons, mas a CPU fica perto de `51,12%`: erro `13,88 pp`, que viola a meta. O limite aplicado chega a 800 requisições; a perturbação não é eliminada em regime. A análise matemática e o Bode estão em `docs/controladores/p.md`.

## PI

$$C_{PI}(s)=22+\frac{6{,}6}{s},\qquad
\Delta_{PI}(s)=6s^3+5s^2+1{,}88s+0{,}264.$$

$$T_{PI}(s)=\frac{0{,}88s+0{,}264}{6s^3+5s^2+1{,}88s+0{,}264}.$$

O projeto por alocação de polos escolhe um par em `−0,279±j0,286` e um polo real em `−0,276 s⁻¹`; a soma das partes reais é limitada pelo coeficiente de `s²`. O Bode fornece margem de fase `66,7°`. A integral elimina o erro constante e a perturbação sustentada; o discreto usa integração condicional contra windup. Na simulação restrita, subida `5,60 s`, acomodação `14,90 s`, sobressinal `3,92%`, limite máximo 1.074 e recuperação em `7,46 s`. A dedução, LGR, Bode e testes de saturação estão em `docs/controladores/pi.md`.

![LGR da malha compensada com PI.](../figures/pi/lgr_pi.png){width=67%}

![Bode da malha aberta compensada com PI.](../figures/pi/bode_pi.png){width=68%}

## PD

O PD ideal é impróprio. Adota-se filtro de primeira ordem com `Kp=12 req/pp`, `Td=1,5 s`, `Tf=1,5 s` e `N=1`:

$$C_{PD}(s)=12\left(1+\frac{1{,}5s}{1{,}5s+1}\right)
=\frac{12(3s+1)}{1{,}5s+1}.$$

$$T_{PD}(s)=\frac{0{,}48}{3s^2+3{,}5s+1{,}48},$$

após o cancelamento exato do fator `3s+1` na transferência da referência.

O zero cancela exatamente o polo da planta em `−1/3` na transferência de referência. A malha fechada é estável; a resposta restrita tem subida `3,66 s`, acomodação `5,65 s`, sobressinal `1,03%` e limite máximo 881. Contudo, sem integral o erro de referência fica em `16,88 pp`, violando a precisão. A limitação do comando linear sem saturador não é estendida indevidamente ao sistema saturado; veja o contraexemplo e a análise em `docs/controladores/pd.md`.

![LGR da malha compensada com PD filtrado.](../figures/pd/lgr_pd.png){width=67%}

![Bode da malha aberta compensada com PD filtrado.](../figures/pd/bode_pd.png){width=68%}

## PID filtrado

Usamos `Kp=26 req/pp`, `Ki=6,6 req/(pp·s)`, `Kd=2 req·s/pp` e `Tf=0,5 s`:

$$C_{PID}(s)=K_p+\frac{K_i}{s}+\frac{K_ds}{T_fs+1}
=\frac{15s^2+29{,}3s+6{,}6}{0{,}5s^2+s}.$$

Para iniciar a sintonia, o PID ideal (`Tf=0`) foi alocado igualando `6(s+p_3)(s²+2σs+ω_n²)`. Daí

$$K_d=\frac{6(2σ+p_3)-5}{0{,}04},\quad
K_p=\frac{6(ω_n²+2σp_3)-1}{0{,}04},\quad
K_i=\frac{6ω_n²p_3}{0{,}04}.$$

A sintonia selecionada tem polos ideais `−0,3154±j0,3230` e `−0,2159 s⁻¹`. O filtro acrescenta um polo e a equação real de malha fechada passa a

$$\Delta_{PID}(s)=3s^4+8{,}5s^3+6{,}1s^2+2{,}172s+0{,}264.$$

$$T_{PID}(s)=\frac{0{,}6s^2+1{,}172s+0{,}264}
{3s^4+8{,}5s^3+6{,}1s^2+2{,}172s+0{,}264}.$$

Seus polos são `−1,9796`, `−0,2165` e `−0,3186±j0,3222 s⁻¹`. A primeira coluna de Routh (`3; 8,5; 5,3334; 1,7513; 0,264`) é positiva. O LGR do controlador **filtrado** usa fator escalar multiplicando todos os ganhos; o Bode da malha compensada dá margem de fase `70,75°` e margem de ganho infinita. As duas figuras evitam confundir a alocação ideal com a implementação filtrada.

![LGR do PID filtrado.](../figures/pid/lgr_pid.png){width=66%}

![Bode da malha aberta com PID filtrado.](../figures/pid/bode_pid.png){width=75%}

No cenário linear, subida `5,61 s`, acomodação `8,69 s`, sobressinal `0,28%`, limite solicitado `672–1.089` e recuperação em `7,45 s`. Com `Ts=0,1 s`, derivada filtrada por Euler regressivo, integral por Euler progressivo, saturação e limite inteiro, os respectivos valores são `5,53 s`, `8,46 s`, `0,78%`, `671–1.093` e `7,33 s`. O erro estacionário é aproximadamente zero nos dois casos. A perturbação causa salto imediato de 8 pp, mas a integral leva `S(0)=0` e a CPU retorna à referência.

![Resposta temporal e limite solicitado do PID.](../figures/pid/resposta_pid.png){width=78%}

No cenário nominal, o PID não satura. Para mostrar windup, executamos um **ensaio adicional**, fora das metas oficiais: referência de 80% por 30 s e depois 65%, mantendo a perturbação em 45 s. A referência inicial excede o máximo estacionário de 76% que a planta permite com `u≤900`, causando saturação. Sem anti-windup, a integral acumula erro e atrasa a recuperação. Com integração condicional, ela congela quando o erro empurra o comando para além do limite.

![Ensaio adicional de windup do PID.](../figures/pid/windup_pid.png){width=78%}

O filtro evita derivada ideal, mas o desempenho ainda pode mudar com ruído, atrasos e parâmetros reais diferentes. A análise completa, incluindo funções de sensibilidade, discretização e perturbação, está em `docs/controladores/pid.md`.

\clearpage

# 25–26. Comparação dos quatro controladores

Todos os quatro projetos adotados são estáveis no modelo linear. Ganhos e margens da malha aberta compensada:

| Controlador | Ganhos adotados | Margens: MG / MF |
|:--|:--|:--|
| P | `Kp=20` | ∞ / sem cruzamento de 0 dB |
| PI | `Kp=22; Ki=6,6` | ∞ / 66,7° |
| PD | `Kp=12; Td=1,5; Tf=1,5` | ∞ / sem cruzamento de 0 dB |
| PID | `Kp=26; Ki=6,6; Kd=2; Tf=0,5` | ∞ / 70,75° |

MG = ∞ indica ausência de cruzamento da fase em −180° em frequência finita. Para P e PD, a magnitude da malha não cruza 0 dB; a MF clássica fica indefinida, representada por ∞ na tabela gerada. As margens não são definidas para o sistema saturado e aparecem apenas como referência do projeto linear.

Na simulação **linear sem restrições**:

| Controlador | Subida (s) | Acomodação (s) | Sobressinal (%) | Erro (pp) | Limite máximo solicitado |
|:--|--:|--:|--:|--:|--:|
| P | 4,25 | 10,27 | 2,52 | 13,89 | 800 |
| PI | 5,66 | 14,41 | 3,30 | ≈0 | 1.069 |
| PD | 3,68 | 5,71 | 0,92 | 16,89 | 900 |
| PID | 5,61 | 8,69 | 0,28 | ≈0 | 1.089 |

Na simulação **restrita** comum (`Ts=0,1 s`):

| Controlador | Subida (s) | Acomodação (s) | Sobressinal (%) | Erro (pp) |
|:--|--:|--:|--:|--:|
| P | 4,21 | 10,29 | 2,62 | 13,88 |
| PI | 5,60 | 14,90 | 3,92 | ≈0 |
| PD | 3,66 | 5,65 | 1,03 | 16,88 |
| PID | 5,53 | 8,46 | 0,78 | ≈0 |

| Controlador | Limite máximo aplicado | Recuperação após 45 s |
|:--|--:|:--|
| P | 800 | não retorna |
| PI | 1.074 | 7,46 s |
| PD | 881 | não retorna |
| PID | 1.093 | 7,33 s |

P e PD terminam abaixo de 65%; seus tempos curtos não demonstram bom seguimento da referência. PI e PID satisfazem as metas a–f no cenário nominal. A tabela completa dos modelos linear e restrito, inclusive ganho e margem de fase e polos, está em `docs/tabela_comparativa.md` e é regenerada dos arquivos em `resultados/`. As curvas sobrepostas mostram CPU absoluta, referência, esforço e rejeição:

![Comparação temporal dos quatro controladores.](../figures/comparacao_teoria/resposta_comparacao.png){width=84%}

![Comparação diante da perturbação.](../figures/comparacao_teoria/perturbacao_comparacao.png){width=78%}

# 27. Escolha e conclusão

O **PID filtrado com integração condicional** oferece o melhor compromisso para o **modelo nominal didático**: frente ao PI restrito, reduz a acomodação de `14,90` para `8,46 s` e o sobressinal de `3,92%` para `0,78%`, mantendo erro praticamente zero, recuperação em `7,33 s` e limite aplicado máximo de 1.093 requisições, abaixo do teto de 1.200. A margem de fase linear é `70,75°`, superior à preferência de 45°. O PI continua alternativa mais simples, também conforme, com menos estados e parâmetros; seria escolha prudente se ruído, atraso e incerteza de planta penalizarem a derivada. A comparação real exigiria identificação experimental e ensaios fora do cenário nominal.

P e PD são estáveis e respeitam o limite, mas falham no erro de regime. Nenhum controlador evita o salto imediato da perturbação porque ela entra na saída; o ganho está na recuperação posterior. A conclusão não extrapola os resultados didáticos para um servidor de produção.

# Código e reprodução

As simulações usam Python 3.10+, NumPy, SciPy e Matplotlib. Na raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m controle_cpu.controllers.pid_analise
.venv/bin/python -m controle_cpu.comparacao
.venv/bin/python -m controle_cpu.graficos_comparativos --figures figures/comparacao_teoria
.venv/bin/python -m pytest -q
```

Os módulos `src/controle_cpu/model.py`, `malha_fechada.py`, `metricas.py` e `controllers/` são o código executável; `resultados/*.json` guarda números usados na comparação. As seções detalhadas dos quatro controladores permanecem em `docs/controladores/` para auditoria dos cálculos e figuras.

# Referência

- Enunciado do Tema 4, **Modelagem e Controle da Utilização de CPU em um Servidor Web**, fornecido para a disciplina e preservado em `docs/enunciados/Tema_4_Modelagem_e_Controle_CPU.txt`. Os parâmetros físicos deste relatório vêm desse enunciado; as sintonias e simulações foram desenvolvidas no projeto.
