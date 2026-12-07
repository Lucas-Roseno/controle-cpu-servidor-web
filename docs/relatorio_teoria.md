# Modelagem e Controle da Utilização de CPU em um Servidor Web

**Instituição:** CEFET-MG (Campus V - Divinópolis) — Engenharia de Computação  
**Disciplina:** Teoria de Controle — Trabalho Prático (Tema 4)  
**Integrantes:** Lucas Roseno, João Marcelo, Ahmed Hachem, Luiz Fernando e Arthur Santana  
**Data:** Dezembro de 2026  
**Repositório (códigos em Python):** <https://github.com/Lucas-Roseno/controle-cpu-servidor-web>  

---

## 1. Introdução e Condições do Problema

Este relatório apresenta o desenvolvimento completo do Tema 4 da disciplina de Teoria de Controle, contemplando os itens de 1 a 27 do roteiro proposto (a interface animada correspondente à parte prática compõe a entrega separada de Laboratório de Teoria de Controle). O problema consiste em controlar a utilização média de CPU de um servidor web ajustando dinamicamente o limite máximo de requisições HTTP concorrentes admitidas pelo sistema.

Na condição nominal de operação, o servidor trabalha com um limite $L_0 = 300$ requisições simultâneas e apresenta utilização média de $\text{CPU}_0 = 40\%$. Deseja-se elevar essa utilização para a referência de $65\%$ (variação desejada de $r = 25$ pontos percentuais, abreviados por pp ao longo do texto) e mantê-la próxima desse patamar mesmo após a entrada de uma sobrecarga externa. O limite total solicitado pelo controlador pode variar entre $300$ e $1.200$ requisições, o que restringe a atuação incremental ao intervalo $0 \le u(t) \le 900$ requisições. Além disso, a partir de $t = 45\text{ s}$ até o fim da simulação em $t = 90\text{ s}$, ocorre um aumento do custo computacional por requisição, modelado como uma perturbação em degrau de $+8\text{ pp}$ somada diretamente na saída da planta.

Conforme destacado no próprio enunciado, as constantes de tempo ($2\text{ s}$ e $3\text{ s}$) e o ganho estático ($0{,}04\text{ pp/requisição}$) são parâmetros didáticos e hipotéticos, adotados para fins de projeto analítico e simulação, não correspondendo a medições levantadas em um servidor real. Na modelagem inicial considera-se leitura ideal de CPU (sem atraso de transporte ou ruído de sensor) e ausência de saturação física da própria CPU no modelo linear. O código-fonte em Python utilizado para gerar os cálculos, tabelas e gráficos está disponível no repositório do grupo em <https://github.com/Lucas-Roseno/controle-cpu-servidor-web>, e o PDF compilado encontra-se em [relatorio_teoria.pdf](relatorio_teoria.pdf) (gerado a partir de `relatorio.tex`).

## 2. Modelagem Matemática da Planta (Itens 1 a 5)

### 2.1 Diagrama de Blocos e Definição das Variáveis (Itens 1 e 2)

A estrutura considerada para o sistema em malha fechada está ilustrada na figura abaixo, identificando a referência incremental $r(t)$, o controlador $C(s)$, o estágio de admissão de requisições, a dinâmica de resposta da carga na CPU, o sensor unitário ideal na realimentação negativa e a perturbação externa $d(t)$ entrando de forma aditiva logo após o segundo bloco da planta.

![Diagrama de blocos do controle de utilização de CPU com perturbação aditiva na saída.](../figures/diagrama_blocos.png)

Para organizar o equacionamento e manter a coerência dimensional em todas as etapas, adotamos as seguintes variáveis incrementais (desvios em relação ao equilíbrio nominal de $300$ requisições e $40\%$ de uso):

- $u(t) = L_s(t) - 300$: incremento solicitado no limite de concorrência, em requisições (req);
- $x(t) = L_e(t) - 300$: variável de estado intermediária que representa o incremento efetivo de requisições admitidas após a dinâmica de atualização do limite, em requisições (req);
- $y(t)$: variação da utilização média da CPU provocada exclusivamente pela planta, em pontos percentuais (pp);
- $d(t)$: perturbação externa de carga somada à saída ($+8\text{ pp}$ para $t \ge 45\text{ s}$), em pp;
- $z(t) = y(t) + d(t)$: variação efetivamente lida pelo sensor ideal, em pp, de forma que a utilização absoluta exibida em percentual vale $\text{CPU}(t) = 40 + z(t)$.

A construção do modelo em variáveis incrementais ao redor de $300$ requisições e $40\%$ de CPU se justifica porque a relação real entre concorrência e uso de processador em servidores é não linear (envolvendo filas, troca de contexto e saturação de hardware em regimes extremos). Assim, o ganho de $0{,}04\text{ pp/req}$ e as duas constantes de tempo valem apenas como linearização local em torno desse ponto de operação, não devendo ser extrapolados para regimes de ociosidade total ou de colapso por sobrecarga. Trabalhar com desvios traz ainda a vantagem direta de anular os termos constantes de equilíbrio, garantindo condições iniciais nulas ($u(0) = x(0) = y(0) = 0$) para aplicar a transformada de Laplace diretamente.

### 2.2 Equações Diferenciais da Planta (Itens 3 e 4)

A primeira etapa representa o atraso de primeira ordem na admissão/atualização do limite de requisições, com constante de tempo $\tau_1 = 2\text{ s}$ e ganho estático unitário:

$$2\frac{dx(t)}{dt} + x(t) = u(t),$$

onde todos os termos possuem unidade de requisições. A segunda etapa descreve a resposta da carga média de CPU frente ao limite efetivamente admitido, com constante de tempo $\tau_2 = 3\text{ s}$ e ganho incremental $k = 0{,}04\text{ pp/req}$:

$$3\frac{dy(t)}{dt} + y(t) = 0{,}04\,x(t),$$

em que cada parcela está expressa em pontos percentuais (pp). Para obter uma única equação diferencial de segunda ordem relacionando $u(t)$ a $y(t)$ sem a perturbação, isolamos $x(t)$ na segunda equação e derivamos ambos os lados em relação ao tempo:

$$x(t) = \frac{3\dot{y}(t) + y(t)}{0{,}04} \quad \Longrightarrow \quad \dot{x}(t) = \frac{3\ddot{y}(t) + \dot{y}(t)}{0{,}04}.$$

Substituindo $x(t)$ e $\dot{x}(t)$ na primeira equação e multiplicando toda a igualdade por $0{,}04$, chegamos a:

$$2\big(3\ddot{y}(t) + \dot{y}(t)\big) + \big(3\dot{y}(t) + y(t)\big) = 0{,}04\,u(t) \quad \Longrightarrow \quad 6\frac{d^2y(t)}{dt^2} + 5\frac{dy(t)}{dt} + y(t) = 0{,}04\,u(t).$$

Cabe observar que $d(t)$ não entra nessa equação diferencial porque a perturbação atua na saída após a dinâmica da planta ($z = y + d$).

### 2.3 Função de Transferência e Resposta em Malha Aberta (Item 5)

Aplicando a transformada de Laplace sob condições iniciais incrementais nulas ($y(0) = 0$ e $\dot{y}(0) = 0$), obtemos a função de transferência da planta:

$$G(s) = \frac{Y(s)}{U(s)} = \frac{0{,}04}{(2s + 1)(3s + 1)} = \frac{0{,}04}{6s^2 + 5s + 1} \quad \left[\frac{\text{pp}}{\text{req}}\right].$$

O sistema não possui zeros finitos e apresenta dois polos reais negativos em $s_1 = -0{,}5\text{ s}^{-1}$ e $s_2 = -1/3 \approx -0{,}3333\text{ s}^{-1}$. Dividindo o denominador por $6$ para comparar com $s^2 + 2\zeta\omega_n s + \omega_n^2$, identificamos $\omega_n = 1/\sqrt{6} \approx 0{,}4082\text{ rad/s}$ e $\zeta = 5/(2\sqrt{6}) \approx 1{,}0206$. Como os dois polos estão no semiplano esquerdo e $\zeta > 1$, a resposta ao degrau em malha aberta é assintoticamente estável, superamortecida e sem oscilações. Para um degrau $u(t) = U_0$, a decomposição em frações parciais fornece:

$$Y(s) = \frac{0{,}04\,U_0}{s(2s + 1)(3s + 1)} = 0{,}04\,U_0\left(\frac{1}{s} + \frac{2}{s + 1/2} - \frac{3}{s + 1/3}\right) \implies y(t) = 0{,}04\,U_0\left(1 + 2e^{-t/2} - 3e^{-t/3}\right).$$

Caso operássemos em malha aberta com $U_0 = 625$ requisições ($L_s = 925$), a CPU chegaria a $65\%$ antes de $t = 45\text{ s}$, mas subiria para $73\%$ após a perturbação sem qualquer correção:

![Comportamento da planta em malha aberta para U₀ = 625 requisições.](../figures/resposta_planta_aberta.png)

## 3. Análise Proporcional e Lugar das Raízes (Itens 6 a 15)

### 3.1 Malha Fechada, Routh-Hurwitz e Regime de Amortecimento (Itens 6, 7 e 8)

Com controlador proporcional $C(s) = K$ ($\text{req/pp}$) e realimentação unitária negativa, temos:

$$T_P(s) = \frac{0{,}04\,K}{6s^2 + 5s + (1 + 0{,}04\,K)}, \qquad \Delta_P(s) = 6s^2 + 5s + (1 + 0{,}04\,K) = 0.$$

Montando o quadro de Routh-Hurwitz:

| Linha | Coluna 1 | Coluna 2 |
|---|---|---|
| $s^2$ | $6$ | $1 + 0{,}04\,K$ |
| $s^1$ | $5$ | $0$ |
| $s^0$ | $1 + 0{,}04\,K$ | |

Para manter todos os termos da primeira coluna positivos, exige-se $1 + 0{,}04\,K > 0 \implies K > -25\text{ req/pp}$. Logo, a malha fechada é assintoticamente estável para qualquer ganho físico $K > 0$. Calculando o discriminante $\Delta = 25 - 24(1 + 0{,}04\,K) = 1 - 0{,}96\,K$, verifica-se resposta não oscilatória ($\Delta \ge 0$) na faixa $0 < K \le 1/0{,}96 \approx 1{,}0417\text{ req/pp}$, com amortecimento crítico ($\zeta = 1$, polo duplo em $-5/12\text{ s}^{-1}$) exatamente em $K = 25/24 \approx 1{,}0417$.

### 3.2 Influência de $K$ e Lugar Geométrico das Raízes (Itens 9, 11, 12, 13 e 14)

Para $K > 1{,}0417$, os polos tornam-se complexos conjugados com $\omega_n(K) = \sqrt{(1 + 0{,}04K)/6}$ e $\zeta(K) = 5/(12\omega_n(K))$. Os dois ramos do LGR partem de $-0{,}5$ e $-0{,}3333\text{ s}^{-1}$ sobre o eixo real, encontram-se no ponto de separação $s = -5/12 \approx -0{,}4167\text{ s}^{-1}$ ($dK/ds = 0$) e seguem verticalmente pelas assíntotas a $\pm 90^\circ$.

![LGR do sistema proporcional.](../figures/p/lgr_p.png)

![Influência de K na frequência natural e no amortecimento.](../figures/p/influencia_kp_p.png)

Polos e indicadores lineares para seis valores positivos de $K$:

| $K$ (req/pp) | Polos de MF ($\text{s}^{-1}$) | $\omega_n$ (rad/s) | $\zeta$ | Subida (s) | Acomodação (s) | Sobressinal (%) | Erro $e_\infty$ (pp) |
|:---|:---|---:|---:|---:|---:|---:|---:|
| 0,5 | $-0{,}477;\; -0{,}357$ | 0,412 | 1,011 | 8,27 | 14,44 | 0,0 | 24,51 |
| 1,0417 | $-0{,}417$ (duplo) | 0,417 | 1,000 | 8,06 | 14,00 | 0,0 | 24,00 |
| 5 | $-0{,}417 \pm j0{,}162$ | 0,447 | 0,932 | 6,77 | 11,30 | 0,0 | 20,83 |
| 20 | $-0{,}417 \pm j0{,}356$ | 0,548 | 0,761 | 4,25 | 10,27 | 2,5 | 13,89 |
| 100 | $-0{,}417 \pm j0{,}812$ | 0,913 | 0,456 | 1,71 | 9,12 | 20,0 | 5,00 |
| 600 | $-0{,}417 \pm j1{,}998$ | 2,041 | 0,204 | 0,59 | 8,40 | 51,9 | 1,00 |

Acima de $K = 1{,}0417$, a parte real dos polos fica travada em $-5/12\text{ s}^{-1}$ (constante de tempo de $2{,}4\text{ s}$). Subir $K$ aumenta apenas a parte imaginária, encurtando a subida mas elevando bastante o sobressinal, enquanto a acomodação quase não melhora. Além disso, para $K > 36$ o salto inicial $25K$ já supera as $900$ requisições disponíveis.

### 3.3 Erro Permanente e Limite da Sintonia Proporcional (Itens 10 e 15)

Sendo a malha de tipo 0, o erro estacionário para $r = 25\text{ pp}$ vale $e_\infty = 25/(1 + 0{,}04K)$ e a parcela permanente da perturbação de $8\text{ pp}$ vale $8/(1 + 0{,}04K)$. Para cumprir sobressinal $M_p \le 10\%$ ($\zeta \ge 0{,}5912$), precisamos de $K \le 49{,}52\text{ req/pp}$; já para obter $e_\infty \le 1\text{ pp}$, seria preciso $K \ge 600\text{ req/pp}$. Como os dois intervalos não se cruzam, o ganho proporcional isolado não atende precisão e sobressinal ao mesmo tempo.

## 4. Projeto e Análise dos Controladores P, PI, PD e PID (Itens 16 a 24)

As metas do item 16 para o degrau de $40\%$ para $65\%$ são: (a) $t_r \le 8\text{ s}$; (b) $t_s \le 18\text{ s}$ (faixa de $2\%$); (c) $M_p \le 10\%$; (d) erro em regime para a referência $\le 1\text{ pp}$; (e) $\text{MF} \ge 45^\circ$ (preferencial); e (f) $300 \le L_s \le 1.200$ requisições. Todos os controladores foram avaliados tanto no modelo linear irrestrito quanto na simulação discreta ($T_s = 0{,}1\text{ s}$) com saturação em $[300,\,1.200]$ e arredondamento inteiro.

### 4.1 Controlador P

Adotamos $C_P(s) = 20\text{ req/pp}$, que respeita (a), (b), (c), (e) e (f) com boa folga de atuação ($L_s \in [418,\,800]$), resultando em $T_P(s) = 0{,}8/(6s^2 + 5s + 1{,}8)$ e polos em $-0{,}417 \pm j0{,}356\text{ s}^{-1}$. No Bode, $|L_P(0)| = 0{,}8$ ($-1{,}94\text{ dB}$) e a curva de módulo fica inteiramente abaixo de $0\text{ dB}$, logo não existe $\omega_c$, a MF não se define e $\text{MG} = \infty$. Na simulação restrita temos $t_r = 4{,}21\text{ s}$, $t_s = 10{,}29\text{ s}$ e $M_p = 2{,}62\%$, mas a CPU estaciona em $51{,}12\%$ ($e_\infty = 13{,}88\text{ pp}$, reprovando no item d). Após a perturbação em $45\text{ s}$, sobram $4{,}44\text{ pp}$ permanentes ($55{,}56\%$ de CPU); a aparente queda do erro contra $65\%$ (para $9{,}44\text{ pp}$) decorre apenas da coincidência de sinal entre a sobrecarga positiva e o erro remanescente.

![Bode da malha aberta compensada com P.](../figures/p/bode_p.png)

![Resposta temporal do controlador P.](../figures/p/resposta_p.png)

### 4.2 Controlador PI

Com $C_{PI}(s) = K_p + K_i/s$, obtemos $\Delta_{PI}(s) = 6s^3 + 5s^2 + (1 + 0{,}04K_p)s + 0{,}04K_i = 0$. Pelo critério de Routh-Hurwitz, a estabilidade exige $0 < K_i < (1 + 0{,}04K_p)/0{,}048$. Como o coeficiente normalizado de $s^2$ vale sempre $5/6$, a soma dos três polos é fixa em $-5/6\text{ s}^{-1}$. Alocando $(s + p_3)(s^2 + 2\sigma s + \omega_n^2)$ com $p_3 = 5/6 - 2\sigma$:

$$K_p = \frac{6(\omega_n^2 + 2\sigma p_3) - 1}{0{,}04}, \qquad K_i = \frac{6\,\omega_n^2\,p_3}{0{,}04}.$$

Escolhendo $\sigma = 0{,}30\text{ s}^{-1}$ e $\zeta = 0{,}7$ ($p_3 = 0{,}2333\text{ s}^{-1}$), obtemos $K_p = 23{,}55$ e $K_i = 6{,}429$, arredondados para $K_p = 24\text{ req/pp}$ e $K_i = 6{,}4\text{ req/(pp}\cdot\text{s)}$ ($T_i = 3{,}75\text{ s}$):

$$C_{PI}(s) = 24 + \frac{6{,}4}{s}, \qquad T_{PI}(s) = \frac{0{,}96s + 0{,}256}{6s^3 + 5s^2 + 1{,}96s + 0{,}256}.$$

A primeira coluna de Routh ($6;\; 5;\; 1{,}6528;\; 0{,}256$) confirma a estabilidade, com polos em $-0{,}304 \pm j0{,}312$ e $-0{,}225\text{ s}^{-1}$. Como o polo real fica próximo do zero em $-0{,}267\text{ s}^{-1}$, sua parcela compensa o sobressinal do par e baixa a acomodação linear para $8{,}76\text{ s}$ (frente a $14{,}53\text{ s}$ caso usássemos partes reais iguais). O Bode fornece $\text{MF} = 69{,}6^\circ$ ($\omega_c = 0{,}251\text{ rad/s}$) e $\text{MG} = \infty$. Na simulação restrita obtêm-se $t_r = 5{,}65\text{ s}$, $t_s = 8{,}55\text{ s}$, $M_p = 1{,}47\%$, erro nulo, $L_s \in [677,\,1.076]$ e recuperação da perturbação em $7{,}54\text{ s}$. Adotamos integração condicional (*clamping*) contra windup, que num teste saturado agressivo ($K_p = 55$, $K_i = 16$) reduz o sobressinal de $27\%$ para $0\%$.

![LGR da malha compensada com PI.](../figures/pi/lgr_pi.png)

![Bode da malha aberta compensada com PI.](../figures/pi/bode_pi.png)

![Resposta nominal do controlador PI.](../figures/pi/resposta_pi.png)

![Efeito do anti-windup sob saturação forçada no PI.](../figures/pi/windup_pi.png)

### 4.3 Controlador PD Filtrado

Usando filtro derivativo de primeira ordem com $K_p = 12\text{ req/pp}$, $T_d = T_f = 1{,}5\text{ s}$ ($N = 1$), cancelamos o fator $(3s + 1)$ na malha nominal mantendo o comando dentro de $[300,\,1.200]$ tanto no degrau inicial quanto na perturbação:

$$C_{PD}(s) = 12\left(1 + \frac{1{,}5s}{1{,}5s + 1}\right) = \frac{12(3s + 1)}{1{,}5s + 1}, \qquad T_{PD}(s) = \frac{0{,}48}{3s^2 + 3{,}5s + 1{,}48}.$$

A primeira coluna de Routh da equação completa $9s^3 + 13{,}5s^2 + 7{,}94s + 1{,}48 = 0$ vale $9;\; 13{,}5;\; 6{,}953;\; 1{,}48$, com polos dominantes em $-0{,}583 \pm j0{,}391\text{ s}^{-1}$. No Bode, $|L_{PD}(0)| = 0{,}48$ ($-6{,}38\text{ dB}$), sem cruzamento de $0\text{ dB}$ (MF indefinida e $\text{MG} = \infty$). Na simulação restrita temos $t_r = 3{,}66\text{ s}$, $t_s = 5{,}65\text{ s}$, $M_p = 1{,}03\%$ e $L_s^{\max} = 881$, porém sem ação integral a CPU para em $48{,}12\%$ ($e_\infty = 16{,}88\text{ pp}$, reprovando no item d).

![LGR da malha compensada com PD filtrado.](../figures/pd/lgr_pd.png)

![Bode da malha aberta compensada com PD filtrado.](../figures/pd/bode_pd.png)

![Resposta temporal do controlador PD.](../figures/pd/resposta_pd.png)

### 4.4 Controlador PID Filtrado e Limitações Físicas do Atuador

Partindo da alocação de polos de 3ª ordem no PID ideal ($6s^3 + (5 + 0{,}04K_d)s^2 + (1 + 0{,}04K_p)s + 0{,}04K_i = 0$) com $\sigma = p_3 = 0{,}30\text{ s}^{-1}$ e $\zeta = 0{,}75$ ($\omega_n = 0{,}40\text{ rad/s}$), resultam exatamente $K_d = 10\text{ req}\cdot\text{s/pp}$, $K_p = 26\text{ req/pp}$ e $K_i = 7{,}2\text{ req/(pp}\cdot\text{s)}$. Para respeitar $u(0^+) = 25(K_p + K_d/T_f) \le 900$, escolhemos $C_{PID}(\infty) = 34\text{ req/pp}$, o que fixa $T_f = 1{,}25\text{ s}$:

$$C_{PID}(s) = 26 + \frac{7{,}2}{s} + \frac{10s}{1{,}25s + 1} = \frac{42{,}5s^2 + 35s + 7{,}2}{1{,}25s^2 + s},$$

$$\Delta_{PID}(s) = 7{,}5s^4 + 12{,}25s^3 + 7{,}95s^2 + 2{,}4s + 0{,}288 = 0, \qquad T_{PID}(s) = \frac{1{,}7s^2 + 1{,}4s + 0{,}288}{\Delta_{PID}(s)}.$$

Pelo quadro de Routh de 4ª ordem, a primeira coluna vale $7{,}50;\; 12{,}25;\; 6{,}4806;\; 1{,}8556;\; 0{,}288$ (estável), com pares conjugados em $-0{,}450 \pm j0{,}194$ e $-0{,}367 \pm j0{,}160\text{ s}^{-1}$. O Bode indica $\text{MF} = 70{,}7^\circ$ ($\omega_c = 0{,}267\text{ rad/s}$) e $\text{MG} = \infty$. Na simulação restrita obtêm-se $t_r = 5{,}41\text{ s}$, $t_s = 8{,}20\text{ s}$, $M_p = 1{,}85\%$, erro nulo, $L_s \in [654,\,1.146]$ e recuperação em $7{,}13\text{ s}$.

![LGR do PID filtrado.](../figures/pid/lgr_pid.png)

![Bode da malha aberta com PID filtrado.](../figures/pid/bode_pid.png)

![Resposta temporal e limite solicitado do PID.](../figures/pid/resposta_pid.png)

Para explicar matematicamente por que a ação derivativa pouco acelera a resposta (item 24), usamos a integral de convolução $y(t) = \int_0^t g(t-\tau)u(\tau)\,d\tau$. Como $g(t) = 0{,}04(e^{-t/3} - e^{-t/2}) \ge 0$, qualquer entrada limitada a $u(\tau) \le 900$ obedece a $y(t) \le 36(1 + 2e^{-t/2} - 3e^{-t/3})$. Essa curva limite só atinge $24{,}5\text{ pp}$ (borda de $2\%$ em torno de $65\%$) em $t = 5{,}85\text{ s}$ (o PD só marca $5{,}65\text{ s}$ porque estaciona em $48{,}1\%$). Além disso, como $K_p(1+N) \le 36$, para $K_p = 26$ resta $N \le 0{,}385$, limitando o avanço máximo de fase da derivada a $9{,}3^\circ$. Forçar polos ideais mais rápidos ($\sigma > 0{,}30$) exige mais de $1.336$ requisições e, sob saturação, piora a acomodação para $8{,}3$ a $11{,}7\text{ s}$.

![Limite de rapidez imposto pelo atuador.](../figures/pid/limite_atuador_pid.png)

![Espaço de projeto do PID por alocação de polos.](../figures/pid/espaco_projeto_pid.png)

### 4.5 Saturação, Quantização Inteira e Amostragem (Item 22)

Na condição nominal nenhum dos quatro controladores satura ($317 \le L_s \le 1.146$). O arredondamento inteiro altera a CPU em no máximo $0{,}012\text{ pp}$ sem gerar ciclos-limite, e períodos de atualização $T_s \le 0{,}5\text{ s}$ preservam folga em todos os indicadores.

## 5. Comparação Geral e Escolha do Controlador (Itens 25 a 27)

Resultados do modelo linear contínuo sem restrições:

| Controlador | Ganhos adotados | Estável? | Subida (s) | Acomod. (s) | Sobres. (%) | Erro (pp) | MG | MF | $L_s^{\max}$ |
|:---|:---|:---|---:|---:|---:|---:|---:|:---|---:|
| P | $K_p=20$ | sim | 4,25 | 10,27 | 2,52 | 13,89 | $\infty$ | indefinida | 800 |
| PI | $K_p=24;\; K_i=6{,}4$ | sim | 5,72 | 8,76 | 0,93 | 0,00 | $\infty$ | 69,6° | 1.073 |
| PD | $K_p=12;\; T_d=T_f=1{,}5$ | sim | 3,68 | 5,71 | 0,92 | 16,89 | $\infty$ | indefinida | 900 |
| PID | $K_p=26;\; K_i=7{,}2;\; K_d=10;\; T_f=1{,}25$ | sim | 5,50 | 8,42 | 1,44 | 0,00 | $\infty$ | 70,7° | 1.153 |

Resultados da simulação discreta com restrições ($T_s = 0{,}1\text{ s}$, saturação em $[300,\,1.200]$ e limite inteiro):

| Controlador | Subida (s) | Acomodação (s) | Sobressinal (%) | Erro ref. (pp) | $L_s^{\max}$ aplicado | Recuperação após 45 s | Atende (a-f)? |
|:---|---:|---:|---:|---:|---:|:---|:---|
| P | 4,21 | 10,29 | 2,62 | 13,88 | 800 | não retorna | não (falha d) |
| PI | 5,65 | 8,55 | 1,47 | $\approx 0$ | 1.076 | 7,54 s | sim |
| PD | 3,66 | 5,65 | 1,03 | 16,88 | 881 | não retorna | não (falha d) |
| PID | 5,41 | 8,20 | 1,85 | $\approx 0$ | 1.146 | 7,13 s | sim |

![Comparação temporal dos quatro controladores.](../figures/comparacao/resposta_comparacao.png)

![Comparação diante da perturbação.](../figures/comparacao/perturbacao_comparacao.png)

Todos os quatro sofrem o mesmo salto imediato de $+8\text{ pp}$ em $t = 45\text{ s}$ ($S(\infty) = 1$), mas somente PI e PID possuem $S(0) = 0$ e retornam aos $65\%$ em cerca de $7\text{ s}$. Escolhemos o **PI com anti-windup por integração condicional** ($K_p = 24\text{ req/pp}$, $K_i = 6{,}4\text{ req/(pp}\cdot\text{s)}$) como melhor solução global: ele cumpre todas as metas com folga e fica praticamente empatado na rapidez com o PID, evitando o gasto extra de $70$ requisições de pico, os $40\%$ a mais de ruído no comando e os dois parâmetros adicionais do derivador filtrado. Essa conclusão aplica-se ao modelo didático proposto; num servidor real, seria necessário identificar experimentalmente a planta e testar a malha sob atrasos e ruídos reais de medição.

## 6. Código e Reprodução

```bash
python3 -m venv .venv && .venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m controle_cpu.controllers.p_analise
.venv/bin/python -m controle_cpu.controllers.pi_analise
.venv/bin/python -m controle_cpu.controllers.pd_analise
.venv/bin/python -m controle_cpu.controllers.pid_analise
.venv/bin/python -m controle_cpu.comparacao
.venv/bin/python -m controle_cpu.graficos_comparativos
.venv/bin/python -m pytest -q
```

## Referências

- OGATA, K. *Engenharia de Controle Moderno*. 5. ed. São Paulo: Pearson Prentice Hall, 2010.
- NISE, N. S. *Engenharia de Sistemas de Controle*. 7. ed. Rio de Janeiro: LTC, 2017.
- DORF, R. C.; BISHOP, R. H. *Sistemas de Controle Modernos*. 13. ed. Rio de Janeiro: LTC, 2018.
- CEFET-MG. *Tema 4: Modelagem e Controle da Utilização de CPU em um Servidor Web*. Roteiro de projeto da disciplina de Teoria de Controle, Campus Divinópolis, 2026.
