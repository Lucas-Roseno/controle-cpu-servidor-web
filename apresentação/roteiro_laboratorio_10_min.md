# Roteiro da apresentação — simulador de controle de CPU

**Tempo máximo:** 10 minutos  
**Formato:** quatro falas, com o simulador aberto o tempo todo e uma breve consulta ao gráfico comparativo.  
**Quem apresenta:** Lucas, Ahmed, Luiz Fernando e Arthur. **João Marcelo não terá fala; Lucas apresentará também o resultado do P.**

## Ideia central

A apresentação deve parecer uma demonstração: **o que queremos controlar, o que acontece no caso normal e o que acontece quando o limite de requisições é atingido**. Depois da visão geral de Lucas, cada integrante conduz um dos três casos de teste. As instruções entre colchetes são ações para quem opera o computador; não precisam ser lidas em voz alta.

| Horário | Pessoa | Parte |
| --- | --- | --- |
| 0:00–2:00 | **Lucas** | Visão geral da tela e resultado do controlador P |
| 2:00–4:45 | **Ahmed** | Caso 1: funcionamento normal com PI e perturbação |
| 4:45–7:10 | **Luiz Fernando** | Caso 2: limite máximo e efeito de desligar o anti-windup; ligação com PD |
| 7:10–9:40 | **Arthur** | Caso 3: limite mínimo, troca para PID e conclusão do grupo |
| 9:40–10:00 | **Margem** | Atraso na troca de janelas ou na simulação |

**Operador sugerido:** Ahmed fica no teclado durante toda a apresentação. Quem estiver falando aponta o elemento na tela. Lucas acompanha o tempo real em um cronômetro separado. O `t` dentro da janela é **tempo simulado**, não o tempo da apresentação.

## Antes de começar

1. Abrir o programa na raiz do repositório com `.venv/bin/python -m controle_cpu.interface` e maximizar a janela. Deixar **PI**, cenário **1 (nominal)**, anti-windup ligado e velocidade **2×**. Pausar logo no começo com **espaço**.
2. Deixar [o gráfico comparativo](../figures/comparacao/resposta_comparacao.png) aberto em segundo plano. Lucas o mostra por cerca de 20 segundos e volta ao simulador.
3. Clicar dentro da janela antes de usar as teclas. Ensaiar as pausas em `t≈46 s`: é quando a mudança visual causada pela perturbação fica fácil de apontar.
4. As teclas `C`, `A`, `1`, `2` e `3` **reiniciam a simulação**. Depois de cada troca, espere a tela começar novamente em `t=0`.

## Fala 1 — Lucas: visão geral e P (0:00–2:00)

**Na tela:** cenário 1 pausado, com o painel de valores à esquerda, a animação no centro, a equação à direita e os gráficos e requisitos embaixo.

> “A ideia do projeto é manter o uso da CPU de um servidor web perto de um valor escolhido. Nosso exemplo começa com **40% de CPU** e queremos chegar a **65%**. Para isso, o controlador regula quantas requisições podem ser atendidas ao mesmo tempo. É uma simulação didática, não uma medição de um servidor real.”

[Apontar **usuários → requisições azuis → admissão → CPU**.]

> “Os círculos representam as requisições. A caixa de admissão limita quantas entram; a barra verde mostra o limite que já está fazendo efeito, e o triângulo laranja mostra o limite pedido. O quadro menor de CPU, à direita da animação, acompanha os últimos 60 segundos. O Python avança a simulação em passos de 0,1 segundo e atualiza juntos os números, a animação e os gráficos. Ao pausar, todos param no mesmo instante.”

[Apontar o painel no canto superior esquerdo, sem ler cada número em voz alta.]

> “Aqui vemos o tempo, a CPU medida, a meta, a diferença entre elas, a carga extra e três formas de olhar o limite: **desejado** pelo controlador, **solicitado** depois da restrição e **efetivo** depois que o sistema responde. A linha `u` mostra quanto o limite solicitado mudou em relação às 300 requisições iniciais. A última linha avisa se o sistema está saturado.”

[Apontar o cronômetro e a faixa verde.]

> “A apresentação do caso vai durar 90 segundos de tempo simulado. Esta marca vermelha indica que uma carga extra entra aos **45 segundos**. A faixa está verde agora e ficará vermelha quando isso acontecer.”

[Mostrar o gráfico comparativo por cerca de 20 segundos.]

> “Também estudamos os quatro controladores. Vou apresentar a parte do **P**: ele reage quando há diferença entre a CPU e a meta, mas, na configuração testada, fica abaixo dos 65% e não corrige completamente o efeito de uma carga constante. Por isso a demonstração ao vivo usa **PI e PID**, que podem ser alternados na interface.”

[Voltar ao simulador. Apontar rapidamente a equação à direita, os **dois gráficos** embaixo e o quadro de **requisitos**. Ahmed detalhará essas áreas no caso 1.]

**Passagem:** “Ahmed vai mostrar o que acontece no uso normal.”

## Fala 2 — Ahmed: caso 1, operação normal (2:00–4:45)

**Ação inicial:** pressionar `1` para confirmar o cenário normal e `R` para reiniciar; usar **espaço** para continuar. O cabeçalho deve indicar **PI** e cenário nominal. Mostrar `+` para aumentar a velocidade e `−` para reduzi-la, apontando o número “×” no alto; depois escolher 2× ou 4× conforme o ensaio.

> “Neste primeiro caso, o controlador é o **PI**. A fórmula à direita mostra os valores escolhidos: **C(s) = 24 + 6,4/s + 0s**. Ela fica fixa enquanto o caso roda; o que muda são os números, a animação e os gráficos. A CPU começa em 40%, sobe e se aproxima da linha de **65%**.”

[Enquanto roda, apontar o mesmo instante no **tempo e CPU do painel**, no movimento das requisições, no minigráfico e nos dois gráficos; pausar e continuar para mostrar que todos acompanham a simulação em Python. Apontar a fórmula, depois o **gráfico inferior esquerdo**: curva azul da CPU, linha pontilhada da meta, faixa cinza de tolerância e cursor preto do instante atual. Apontar o **gráfico inferior central**: limite desejado tracejado, solicitado laranja e efetivo verde. Dizer que as áreas hachuradas indicam limites proibidos, mas **neste caso não ocorre saturação**.]

> “O gráfico da esquerda mostra a CPU; o do meio mostra o limite de requisições usado para controlá-la. Os dois se desenham ao mesmo tempo que os valores do painel mudam. No quadro da direita, os testes começam como ‘aguardando’ ou ‘em avaliação’ e passam a mostrar se foram atendidos.”

[Deixar a simulação chegar a `t≈46 s`; pausar com **espaço**. Apontar **três sinais do mesmo evento**: carga extra `+8 pp` no painel, faixa vermelha sobre a animação e requisições vermelhas maiores. Depois apontar o salto da CPU no minigráfico e no gráfico maior.]

> “Aos 45 segundos entra a carga extra. A faixa muda de cor, aparecem requisições pesadas e a CPU sobe de repente. O PI reduz o limite de concorrência e traz a CPU de volta para perto dos 65%.”

[Continuar até **`t=90 s`** para o último resultado do quadro ficar definitivo. Apontar as cinco linhas do quadro, uma por vez: **subida, acomodação, sobressinal, erro em regime e recuperação**.]

> “Aqui estão os cinco resultados pedidos pelo professor. Vou apontar a **meta, o valor medido e o status** de cada linha: subida **5,65 s**, acomodação **8,55 s**, sobressinal **1,47%**, erro permanente perto de **0 pp** e recuperação **7,54 s**. No caso normal, o PI atende aos cinco. A meta de **18 segundos para recuperação** foi uma escolha do nosso grupo; o enunciado pede mostrar a recuperação, mas não fixa esse número.”

**Passagem:** “No caso normal não batemos nos limites. Luiz vai mostrar o que acontece quando o controlador pede mais do que podemos liberar.”

## Fala 3 — Luiz Fernando: caso 2, limite máximo (4:45–7:10)

**Ação inicial:** pressionar `2`. O programa reinicia com meta de **74%** e PI. **Pausar logo no começo**, pois a saturação máxima ocorre no início; se passar, pressionar `R` e pausar rapidamente.

> “Agora pedimos mais CPU: a meta é **74%**. Para chegar lá depressa, o controlador tenta liberar mais de **1.200 requisições**. Esse é o máximo permitido. Vejam a diferença: o número ‘desejado’ passa do limite, mas o ‘solicitado’ fica em **1.200**. O efetivo ainda está acompanhando.”

[Apontar, na caixa de admissão, **borda vermelha, ‘SATURADO’, triângulo no limite, barra verde e os valores desejado/solicitado/efetivo**. No gráfico central, apontar **tracejado acima de 1.200, laranja preso no teto, verde chegando depois, área hachurada e pontos vermelhos**. Apontar “SIM (máximo 1.200)” no painel esquerdo.]

> “É aqui que a saturação aparece de verdade: a curva tracejada mostra o pedido que não pode ser atendido, enquanto a laranja mostra o limite que o programa realmente aplica. Os pontos vermelhos marcam os instantes em que isso aconteceu.”

[Continuar a simulação em 4× até o fim; apontar o quadro de resultados. Depois pressionar `A` para **desligar o anti-windup**. A tela reinicia; mostrar a nota vermelha sob a equação e acelerar até passar de `t=45 s`.]

> “Agora desligamos uma proteção chamada **anti-windup**. Enquanto o limite está travado, o controlador continua acumulando um pedido exagerado. Observem que a linha desejada se afasta mais da linha aplicada. O resultado piora: a acomodação passa de **18 segundos**, e o quadro marca **‘NÃO ATENDE’**.”

**Ligação com a parte de Luiz:** “Na comparação que fizemos, o **PD** também responde rápido, mas deixa erro permanente. Este caso mostra por que olhar só a rapidez não basta: também precisamos observar limites e requisitos.” Não dizer que o PD está selecionado; **a tela está com PI**.

**Ação de passagem:** pressionar `A` outra vez para **religar o anti-windup**. Apontar que a nota vermelha desapareceu. “Arthur vai mostrar o outro limite, quando precisamos reduzir a entrada.”

## Fala 4 — Arthur: caso 3, limite mínimo e PID (7:10–9:40)

**Ação inicial:** pressionar `3`. O programa reinicia com **PI**, meta de 65% e uma carga extra maior, de **+24 pontos percentuais em `t=45 s`**. Avançar em 4× ou 8× até perto de `t=46 s` e pausar.

> “Neste terceiro caso, a carga extra é bem maior. Quando ela entra, a CPU salta e o controlador tenta liberar **menos de 300 requisições** para compensar. Mas 300 é o mínimo permitido. Por isso o número desejado cai abaixo de 300, enquanto o solicitado para em **300**.”

[Apontar **faixa vermelha, círculos vermelhos, CPU subindo**, aviso **“SATURADO”** e “SIM (mínimo 300)” no painel. No gráfico de limite, apontar **área hachurada inferior, curva desejada abaixo de 300, curva laranja parada em 300, curva verde descendo depois e pontos vermelhos**.]

> “É a saturação do outro lado. O programa nunca aplica um limite menor que 300, mesmo que o controlador peça isso. A curva verde demora um pouco a acompanhar porque o efeito da mudança não é instantâneo.”

[Pressionar `C` para trocar de **PI para PID**; o caso 3 reinicia. Apontar o cabeçalho e a **equação à direita**, que agora inclui a parte derivativa e a nota de filtro. Avançar novamente até a perturbação.]

> “A tecla `C` troca o controlador. A fórmula à direita agora mostra **C(s) = 26 + 7,2/s + 10s**, e a simulação recomeçou para compararmos no mesmo caso. Ele também reage à carga extra e respeita o mínimo de 300. A nota abaixo da equação informa que a parte derivativa usa um filtro.”

[Apontar a mudança da fórmula, o gráfico da CPU, o de limite e o quadro de requisitos. Se o tempo permitir, deixar chegar a `t=90 s` antes de falar de recuperação.]

> “No conjunto de testes do projeto, PI e PID conseguiram controlar a CPU no caso normal. O grupo recomenda o **PI** para este modelo porque já atende às metas com uma solução mais simples. Os números são da simulação; não descrevem o comportamento de um servidor real.”

**Precisão de autoria:** o PID e a conclusão eram responsabilidade atribuída a Arthur, mas os arquivos finais foram concluídos por Lucas. Arthur pode explicar o caso e apresentar a conclusão do grupo sem afirmar que implementou o PID, caso isso não corresponda à participação dele.

## Lista rápida para conferir se toda a tela apareceu

- [ ] **Alto da tela:** título, nome do caso, PI/PID, velocidade e indicação de pausa.
- [ ] **Painel esquerdo:** tempo, CPU, meta, erro, carga extra, limite desejado, solicitado, efetivo, `u` e estado de saturação.
- [ ] **Cronômetro:** barra azul, duração de 90 s e marca vermelha em 45 s.
- [ ] **Centro:** usuários, requisições azuis e vermelhas, admissão, barra verde, triângulo laranja, limite mínimo/máximo e minigráfico de CPU.
- [ ] **Faixa de perturbação:** verde antes e vermelha depois de 45 s.
- [ ] **Direita:** fórmula PI e PID, valores escolhidos, nota de anti-windup e nota do filtro no PID.
- [ ] **Gráfico esquerdo:** CPU, referência, faixa de tolerância, perturbação e cursor de tempo.
- [ ] **Gráfico central:** desejado, solicitado, efetivo, áreas hachuradas e pontos de saturação.
- [ ] **Quadro de requisitos:** as cinco linhas, valores medidos e mudanças de status.
- [ ] **Rodapé e teclas:** espaço (pausa), `R` (reinício), `+`/`−` (velocidade), `C` (PI/PID), `A` (anti-windup), `1`/`2`/`3` (casos).

## Apoio para perguntas, sem ler durante os 10 minutos

- **O que são os três casos?** `1`: normal, 40%→65% e carga extra de +8 pp após 45 s; `2`: meta de 74%, com saturação no máximo de 1.200; `3`: meta de 65% e carga de +24 pp, com saturação no mínimo de 300.
- **O que significa saturação?** O controlador pode pedir um limite fora de 300–1.200, mas o programa corta o comando aplicado nessa faixa e o arredonda para um número inteiro de requisições.
- **O que significa anti-windup?** Proteção para a parte integral não acumular pedido excessivo enquanto o limite está travado. A tecla `A` permite comparar com e sem essa proteção.
- **Por que não mostramos P e PD no botão `C`?** A interface final alterna apenas PI e PID. Os quatro controladores foram estudados na parte teórica e estão no gráfico comparativo; Lucas cobre o P e Luiz menciona o PD.
- **Quando a recuperação vira ‘ATENDE’?** Somente ao fim da simulação, em `t=90 s`; em `t=60 s` ela ainda pode aparecer ‘em avaliação’.
- **Como encerrar?** Fechar a janela ou pressionar `Ctrl+C` no terminal. O programa também aceita opções para escolher caso/controlador e gerar imagem ou vídeo sem abrir a janela; isso não precisa ser demonstrado nos 10 minutos.

**Ensaio recomendado:** verificar o tempo com a janela no computador da apresentação. O cenário 2 satura logo no início; o cenário 3 só mostra a saturação mínima depois da perturbação em 45 s. O PDF anterior deste roteiro ainda corresponde à versão de cinco falas; **somente este Markdown foi revisado agora**.
