---
title: "Modelagem e controle da utilização de CPU em um servidor web"
subtitle: "Tema 4 — Relatório técnico da disciplina Teoria de Controle"
author: "Lucas Roseno, João Marcelo, Ahmed, Luiz Fernando e Arthur Santana"
date: "30 de novembro de 2026"
lang: pt-BR
papersize: a4
geometry: margin=2cm
fontsize: 10pt
mainfont: "DejaVu Sans"
monofont: "DejaVu Sans Mono"
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
  - \usepackage{etoolbox}
  - \AtBeginEnvironment{longtable}{\footnotesize}
---

# Escopo e hipóteses

Este relatório atende ao Tema 4 da disciplina **Teoria de Controle**, itens 1 a 27 do [enunciado preservado](https://github.com/Lucas-Roseno/controle-cpu-servidor-web/blob/main/docs/enunciados/Tema_4_Modelagem_e_Controle_CPU.txt). A interface animada do trabalho de Laboratório é outra entrega. O código-fonte completo das simulações está no repositório do grupo: <https://github.com/Lucas-Roseno/controle-cpu-servidor-web>. Os números da planta são **hipotéticos** e não são medições de um servidor. A medição de CPU é ideal, sem atraso ou ruído; a dinâmica linear é local e a CPU não é saturada no modelo linear.

O servidor opera nominalmente com 300 requisições concorrentes e 40% de CPU. A referência passa para 65% (`r=25` pontos percentuais, pp). O limite de concorrência solicitado é de 300 a 1.200 requisições, portanto o comando incremental aplicado satisfaz `0 ≤ u ≤ 900`. A perturbação de carga é um degrau de `+8 pp` **somado à saída da planta** em `t=45 s`; a simulação termina em 90 s.

# 1–5. Modelo físico e função de transferência

O diagrama identifica referência, controlador, admissão, resposta da CPU, sensor ideal e perturbação externa:

![Diagrama de blocos da malha de controle.](../figures/diagrama_blocos.png){width=100%}

Definimos `u` como incremento solicitado do limite (requisições), `x` como incremento admitido (requisições), `y` como variação da CPU causada pela planta (pp), `d` como perturbação (pp) e `z=y+d` como variação medida (pp). A CPU absoluta é `40+z` em %.

**Por que o ponto nominal.** O modelo descreve variações em torno de 300 requisições e 40% de CPU porque o ganho de 0,04 pp/requisição e as constantes de tempo são aproximações locais, válidas perto dessa condição de operação. Com variáveis incrementais, o ponto nominal corresponde a `u=x=y=0`: as condições iniciais são nulas, as equações ficam lineares, sem termos constantes, e a função de transferência pode ser aplicada diretamente. O modelo não deve ser extrapolado para outros perfis de carga ou para sobrecarga.

As equações das duas etapas, com constantes de tempo em segundos, são

$$2\dot x+x=u,\qquad 3\dot y+y=0{,}04x.$$

Na primeira, cada termo está em requisições; na segunda, em pp. Para eliminar `x`, isola-se essa variável na segunda equação e deriva-se o resultado:

$$x=\frac{3\dot y+y}{0{,}04},\qquad \dot x=\frac{3\ddot y+\dot y}{0{,}04}.$$

Substituindo na primeira e multiplicando por 0,04:

$$2(3\ddot y+\dot y)+(3\dot y+y)=0{,}04u\;\;\Rightarrow\;\;6\ddot y+5\dot y+y=0{,}04u,$$

sem colocar `d` dentro da planta. Com condições iniciais incrementais nulas,

$$G(s)=\frac{Y(s)}{U(s)}=\frac{0{,}04}{(2s+1)(3s+1)}=\frac{0{,}04}{6s^2+5s+1}.$$

Os polos são `−0,5` e `−0,3333 s⁻¹`, não há zeros finitos, a frequência natural é `1/√6 ≈ 0,4082 rad/s` e o amortecimento é `5/(2√6) ≈ 1,0206`. O degrau da planta é estável, superamortecido e não oscilatório. Para um comando constante `U₀`, `y(t)=0,04U₀[1+2e^(−t/2)−3e^(−t/3)]`; o valor final é `0,04U₀`. Em malha aberta, `U₀=625` levaria a 65% antes da perturbação e 73% depois.

# 6–15. Malha proporcional e limites estruturais

Com `C(s)=K`, a transferência da referência à medição é

$$T_P(s)=\frac{0{,}04K}{6s^2+5s+1+0{,}04K},\qquad
\Delta_P(s)=6s^2+5s+1+0{,}04K.$$

A primeira coluna de Routh é `6, 5, 1+0,04K`. A malha é assintoticamente estável para `K>−25`, portanto para todo ganho físico `K>0`. O discriminante `1−0,96K` mostra resposta não oscilatória para `0<K≤1,0417`. Acima disso, os polos são conjugados com parte real fixa em `−5/12 s⁻¹`; aumentar `K` eleva a frequência natural `ωₙ=√((1+0,04K)/6)` e reduz o amortecimento `ζ=5/(12ωₙ)`. O LGR parte dos polos da planta `−1/2` e `−1/3`, une-se no ponto de separação `−5/12` (para `K=1,0417`) e segue por assíntotas verticais. Polos para ganhos positivos selecionados:

| K (req/pp) | Polos (s⁻¹) | ωₙ (rad/s) | ζ | Subida (s) | Acomodação (s) | Sobressinal (%) | Erro (pp) |
|:----|:---------|---:|---:|---:|-----:|-----:|---:|
| 0,5 | −0,477; −0,357 | 0,412 | 1,011 | 8,27 | 14,44 | 0,0 | 24,51 |
| 1,0417 | −0,417 (duplo) | 0,417 | 1,000 | 8,06 | 14,00 | 0,0 | 24,00 |
| 5 | −0,417 ± j0,162 | 0,447 | 0,932 | 6,77 | 11,30 | 0,0 | 20,83 |
| 20 | −0,417 ± j0,356 | 0,548 | 0,761 | 4,24 | 10,27 | 2,5 | 13,89 |
| 100 | −0,417 ± j0,812 | 0,913 | 0,456 | 1,71 | 9,12 | 20,0 | 5,00 |
| 600 | −0,417 ± j1,998 | 2,041 | 0,204 | 0,59 | 8,40 | 51,9 | 1,00 |

Os tempos e o sobressinal são do modelo linear sem restrições, em relação ao valor final de cada resposta. Com `K>36`, o comando inicial `25K` já ultrapassa as 900 requisições disponíveis.

**Polos e rapidez da resposta.** A parte real dos polos define a velocidade com que o transitório decai, e a parte imaginária define a oscilação. Até `K=1,0417`, o polo mais lento se desloca de `−1/3` para `−5/12` e a resposta acelera sem oscilar. Acima desse ganho, a parte real não muda mais: o transitório decai com `e^(−5t/12)` (constante de tempo de 2,4 s) para qualquer `K`. Aumentar `K` eleva apenas a parte imaginária, o que encurta a subida, de 8,06 s para 0,59 s na tabela, mas aumenta o sobressinal até 51,9%. A acomodação melhora pouco, de 10,27 s com `K=20` para 8,40 s com `K=600`.

![LGR do sistema proporcional.](../figures/p/lgr_p.png){width=72%}

![Influência de K na frequência natural e no amortecimento.](../figures/p/influencia_kp_p.png){width=80%}

Para a referência de 25 pp, o erro estacionário é `25/(1+0,04K)`; a parte permanente de uma perturbação de 8 pp é `8/(1+0,04K)`. Um `K` finito não elimina nenhum deles. Sobressinal de até 10% requer `K≤49,52` aproximadamente, enquanto erro de até 1 pp exige `K≥600`. As faixas não se intersectam: o ajuste apenas proporcional não satisfaz simultaneamente precisão e sobressinal.

# 16–24. Projeto dos controladores

As metas comuns são subida 10–90% `≤8 s`, acomodação em 2% `≤18 s`, sobressinal `≤10%`, erro de referência `≤1 pp`, margem de fase **preferencial** `≥45°` e limite solicitado entre 300 e 1.200 requisições. As métricas de transitório são calculadas antes da perturbação e em relação ao valor final da própria malha; o erro em regime é sempre comparado à referência de 65%. A margem é do sistema linear contínuo. Para cada controlador há simulação linear irrestrita e simulação discreta (`Ts=0,1 s`) com saturação em 300–1.200 e limite inteiro.

## P

`C_P(s)=20 req/pp` produz polos `−0,417±j0,356 s⁻¹`; a malha é estável e `|L(jω)|≤0,8<1`, logo **não há cruzamento de 0 dB**. A MF clássica não está definida; a **margem de módulo** é `1 − 0,8 = 0,20`, equivalente a `1,94 dB` de folga. MG permanece infinita. No cenário discreto, subida `4,21 s`, acomodação `10,29 s` e sobressinal `2,62%` parecem bons, mas a CPU fica perto de `51,12%`: erro `13,88 pp`, que viola a meta. O limite solicitado fica entre 418 e 800 requisições; a perturbação só é atenuada pelo fator `1/(1+0,04K)=0,556`.

![Resposta do controlador P.](../figures/p/resposta_p.png){width=78%}

## PI

$$C_{PI}(s)=24+\frac{6{,}4}{s},\qquad
\Delta_{PI}(s)=6s^3+5s^2+1{,}96s+0{,}256,$$

$$T_{PI}(s)=\frac{0{,}96s+0{,}256}{6s^3+5s^2+1{,}96s+0{,}256}.$$

Routh exige `0<Ki<(1+0,04Kp)/0,048`; para `Kp=24`, `Ki<40,83`. Como o coeficiente de `s²` não depende dos ganhos, a soma dos polos do PI é sempre `−5/6 s⁻¹`. Isso limita a parte real do polo mais lento a `5/18 s⁻¹`, mas **não** limita a acomodação de 2%, que depende também dos resíduos dos modos. Por alocação de polos, com $(s+p_3)(s^2+2\sigma s+\omega_n^2)$ e $p_3=5/6-2\sigma$,

$$K_p=\frac{6(ω_n^2+2σp_3)-1}{0{,}04},\qquad K_i=\frac{6ω_n^2p_3}{0{,}04}.$$

O projeto usa `σ=0,30`, `ζ=0,7` ($p_3=0{,}233$), que dá `Kp=23,55` e `Ki=6,429`, arredondados para `Kp=24` e `Ki=6,4`. Os polos ficam em `−0,304±j0,312` e `−0,225 s⁻¹`. O polo real é mais lento que 5/18, mas fica perto do zero do PI (`−0,267`) e sua parcela compensa o sobressinal do par: a acomodação cai para 8,8 s, contra 14,5 s no projeto com partes reais iguais. O Bode fornece MF `69,6°` e MG infinita. Na simulação restrita: subida `5,65 s`, acomodação `8,55 s`, sobressinal `1,47%`, limite entre 677 e 1.076 e recuperação da perturbação em `7,54 s`. A integração condicional é mantida contra windup; num PI agressivo saturado (`Kp=55`, `Ki=16`), ela reduz o sobressinal de 27% para 0%.

![LGR da malha compensada com PI.](../figures/pi/lgr_pi.png){width=67%}

![Bode da malha aberta compensada com PI.](../figures/pi/bode_pi.png){width=68%}

![Resposta do controlador PI.](../figures/pi/resposta_pi.png){width=78%}

## PD

O PD ideal é impróprio. Adota-se filtro de primeira ordem com `Kp=12 req/pp`, `Td=1,5 s`, `Tf=1,5 s` e `N=1`:

$$C_{PD}(s)=12\left(1+\frac{1{,}5s}{1{,}5s+1}\right)
=\frac{12(3s+1)}{1{,}5s+1},\qquad
T_{PD}(s)=\frac{0{,}48}{3s^2+3{,}5s+1{,}48},$$

após o cancelamento exato do fator `3s+1` na transferência da referência. A malha fechada é estável, sem cruzamento de 0 dB; a resposta restrita tem subida `3,66 s`, acomodação `5,65 s`, sobressinal `1,03%` e limite máximo 881. Contudo, sem integral o erro de referência fica em `16,88 pp`, violando a precisão. Manter o comando linear na faixa exige `Kp(1+N)≤36` no degrau de referência e `N≤25/[8(1+0,04Kp)]−1` no degrau de perturbação. Com `Kp=12`, isso dá `N≤1,11`, e o projeto usa `N=1`. Erro de 1 pp exigiria `Kp≥600`.

![LGR da malha compensada com PD filtrado.](../figures/pd/lgr_pd.png){width=67%}

![Bode da malha aberta compensada com PD filtrado.](../figures/pd/bode_pd.png){width=68%}

![Resposta do controlador PD.](../figures/pd/resposta_pd.png){width=78%}

## PID filtrado

Com `Tf=0`, a equação característica é `6s³+(5+0,04Kd)s²+(1+0,04Kp)s+0,04Ki`. Diferentemente do PI, `Kd` altera o coeficiente de `s²`. A alocação com $6(s+p_3)(s^2+2\sigma s+\omega_n^2)$ dá

$$K_d=\frac{6(2σ+p_3)-5}{0{,}04},\quad
K_p=\frac{6(ω_n^2+2σp_3)-1}{0{,}04},\quad
K_i=\frac{6ω_n^2p_3}{0{,}04}.$$

Escolhendo os três polos com parte real `−0,30` ($\sigma=p_3=0{,}30$, `ζ=0,75`, $\omega_n=0{,}40$), obtêm-se exatamente `Kd=10 req·s/pp`, `Kp=26 req/pp` e `Ki=7,2 req/(pp·s)`. O filtro é escolhido pelo atuador: o comando salta `25·C(∞)`, com `C(∞)=Kp+Kd/Tf`, e `u≤900` exige `C(∞)≤36`. Com `C(∞)=34`, `Tf=10/(34−26)=1,25 s`:

$$C_{PID}(s)=26+\frac{7{,}2}{s}+\frac{10s}{1{,}25s+1}
=\frac{42{,}5s^2+35s+7{,}2}{1{,}25s^2+s},$$

$$\Delta_{PID}(s)=7{,}5s^4+12{,}25s^3+7{,}95s^2+2{,}4s+0{,}288,\qquad
T_{PID}(s)=\frac{1{,}7s^2+1{,}4s+0{,}288}{\Delta_{PID}(s)}.$$

Os polos de malha fechada são dois pares complexos conjugados: `−0,450±j0,194` e `−0,367±j0,160 s⁻¹`; a primeira coluna de Routh (`7,5; 12,25; 6,48; 1,86; 0,288`) é positiva. O filtro é lento porque o atuador não admite um salto maior, por isso os polos filtrados diferem dos ideais e o desempenho é aferido por simulação. O Bode dá MF `70,7°` e MG infinita. Na simulação restrita: subida `5,41 s`, acomodação `8,20 s`, sobressinal `1,85%`, limite entre 654 e 1.146 e recuperação em `7,13 s`.

![LGR do PID filtrado.](../figures/pid/lgr_pid.png){width=66%}

![Bode da malha aberta com PID filtrado.](../figures/pid/bode_pid.png){width=72%}

![Resposta temporal e limite solicitado do PID.](../figures/pid/resposta_pid.png){width=78%}

**Limitações demonstradas (item 24).** *Teorema 1:* como a resposta impulsiva $g(t)=0{,}04\,(e^{-t/3}-e^{-t/2})$ é não negativa, qualquer comando com `0≤u≤900` satisfaz $y(t)\le 36\,[1+2e^{-t/2}-3e^{-t/3}]$. A faixa de 2% exige `y≥24,5 pp`, o que só ocorre para `t≥5,85 s`: **nenhum controlador leva a CPU à faixa de 2% em torno de 65% antes de 5,85 s** com este atuador. O PD acomoda em 5,65 s porque estabiliza em 48%, e não em 65%. *Proposição 2:* a parte PD é um avanço com razão `1+N`, `N=Kd/(Kp·Tf)`, e `Kp(1+N)≤36` limita o avanço de fase máximo `arcsen(N/(N+2))` a 9,3° para `Kp=26`. Uma varredura com polos ideais mais rápidos (σ de 0,31 a 0,50) leva o limite solicitado a 1.336–6.550 requisições e, com saturação, piora a acomodação (8,3–11,7 s, contra 8,2 s do adotado). O PID adotado é o mais rápido dessa família que respeita a faixa.

![Limite de rapidez imposto pelo atuador.](../figures/pid/limite_atuador_pid.png){width=74%}

![Espaço de projeto do PID por alocação de polos.](../figures/pid/espaco_projeto_pid.png){width=96%}

## Saturação, arredondamento e windup (item 22)

Nenhum dos quatro controladores adotados satura no cenário nominal: os limites aplicados ficam entre 317 e 1.146 requisições. O arredondamento do limite para inteiro (uma requisição vale 0,04 pp) altera a CPU em no máximo 0,009 pp (P), 0,005 pp (PI), 0,012 pp (PD) e 0,008 pp (PID), muito abaixo da tolerância de 1 pp, sem ciclo-limite. P e PD não têm integrador e não sofrem windup. PI e PID usam integração condicional; nos ensaios com saturação forçada (PI agressivo e referência de 80% no PID), ela evita o sobressinal e a demora de recuperação causados pelo acúmulo da integral. Os períodos de atualização recomendados são `Ts≤0,5 s` para P, PI e PID e `Ts≤1 s` para PD.

# 25–26. Comparação dos quatro controladores

Os quatro projetos são estáveis. A tabela reúne os resultados do modelo **linear sem restrições**:

| Controlador | Ganhos | Estável? | Subida (s) | Acomod. (s) | Sobres. (%) | Erro (pp) | MG | MF | Limite máx. solicitado |
|:------|:-----------|:-----|----:|-----:|----:|----:|--:|:------|------:|
| P | Kp=20 | sim | 4,25 | 10,27 | 2,52 | 13,89 | ∞ | indefinida | 800 |
| PI | Kp=24; Ki=6,4 | sim | 5,72 | 8,76 | 0,93 | ≈0 | ∞ | 69,6° | 1.073 |
| PD | Kp=12; Td=1,5; Tf=1,5 | sim | 3,68 | 5,71 | 0,92 | 16,89 | ∞ | indefinida | 900 |
| PID | Kp=26; Ki=7,2; Kd=10; Tf=1,25 | sim | 5,50 | 8,42 | 1,44 | ≈0 | ∞ | 70,7° | 1.153 |

MG = ∞ indica que a fase não cruza −180° em frequência finita. Em P e PD, o módulo da malha aberta não cruza 0 dB, por isso a MF é indefinida e o requisito de margem não é restritivo. As margens valem só para o modelo linear.

Na simulação **restrita** comum (`Ts=0,1 s`):

| Controlador | Subida (s) | Acomodação (s) | Sobressinal (%) | Erro (pp) | Limite máximo aplicado | Recuperação após 45 s |
|:--|--:|--:|--:|--:|--:|:--|
| P | 4,21 | 10,29 | 2,62 | 13,88 | 800 | não retorna |
| PI | 5,65 | 8,55 | 1,47 | ≈0 | 1.076 | 7,54 s |
| PD | 3,66 | 5,65 | 1,03 | 16,88 | 881 | não retorna |
| PID | 5,41 | 8,20 | 1,85 | ≈0 | 1.146 | 7,13 s |

P e PD terminam abaixo de 65%; seus tempos curtos não demonstram bom seguimento da referência. PI e PID satisfazem as metas a–f no cenário nominal. As curvas sobrepostas mostram CPU absoluta, referência, esforço e rejeição:

![Comparação temporal dos quatro controladores.](../figures/comparacao/resposta_comparacao.png){width=84%}

![Comparação diante da perturbação.](../figures/comparacao/perturbacao_comparacao.png){width=78%}

Diante da perturbação, todos sofrem o mesmo salto de 8 pp em `t=45 s`, pois `S(∞)=1`. P e PD só atenuam o efeito permanente (para 4,44 e 5,41 pp, respectivamente) e terminam longe de 65%. PI e PID, com `S(0)=0`, voltam à faixa de 65 ± 0,5% em cerca de 7 s, com curvas quase sobrepostas.

# 27. Escolha e conclusão

O **PI com integração condicional** (`Kp=24`, `Ki=6,4`) oferece o melhor compromisso para o **modelo nominal didático**. Ele atende a todos os requisitos com folga (acomodação de 8,55 s, sobressinal de 1,47%, erro nulo, MF de 69,6° e limite máximo de 1.076 requisições) e é o mais simples dos controladores que atendem a precisão.

O PID também atende a–f, mas a derivada não traz ganho relevante nesta planta. O equilíbrio em 65% consome 625 das 900 requisições disponíveis, nenhum controlador acomoda em 65% antes de 5,85 s (Teorema 1) e o salto permitido no comando limita o avanço de fase da derivada a menos de 10° (Proposição 2). Frente ao PI, o PID ganha 0,35 s na acomodação e 0,41 s na recuperação, mas tem sobressinal um pouco maior, 70 requisições a menos de folga de atuação, cerca de 40% mais ruído no comando e dois parâmetros a mais. O PID só seria preferível se o atuador tivesse mais folga acima do equilíbrio.

P e PD são estáveis e respeitam o limite, mas falham no erro de regime. Nenhum controlador evita o salto imediato da perturbação porque ela entra na saída; o ganho está na recuperação posterior. A conclusão não extrapola os resultados didáticos para um servidor de produção: uma decisão real exigiria identificação experimental e ensaios com ruído e atraso.

# Código e reprodução

O código-fonte completo está em <https://github.com/Lucas-Roseno/controle-cpu-servidor-web>. As simulações usam Python 3.10+, NumPy, SciPy e Matplotlib. Na raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m controle_cpu.controllers.p_analise
.venv/bin/python -m controle_cpu.controllers.pi_analise
.venv/bin/python -m controle_cpu.controllers.pd_analise
.venv/bin/python -m controle_cpu.controllers.pid_analise
.venv/bin/python -m controle_cpu.comparacao
.venv/bin/python -m controle_cpu.graficos_comparativos
.venv/bin/python -m pytest -q
```

Os módulos `src/controle_cpu/model.py`, `malha_fechada.py`, `metricas.py` e `controllers/` são o código executável; `resultados/*.json` guarda números usados na comparação. As seções detalhadas dos quatro controladores permanecem em `docs/controladores/` para auditoria dos cálculos e figuras.

# Referência

- Enunciado do Tema 4, **Modelagem e Controle da Utilização de CPU em um Servidor Web**, fornecido para a disciplina e [preservado no repositório](https://github.com/Lucas-Roseno/controle-cpu-servidor-web/blob/main/docs/enunciados/Tema_4_Modelagem_e_Controle_CPU.txt). Os parâmetros físicos deste relatório vêm desse enunciado; as sintonias e simulações foram desenvolvidas no projeto.
