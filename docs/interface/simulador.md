# Simulador gráfico — Laboratório (entrega final de 01/12/2026)

Interface animada do Tema 4, construída a partir do [design congelado](design_congelado.md). O código está em [`src/controle_cpu/interface/`](../../src/controle_cpu/interface/).

![Simulador no cenário nominal, ao fim da simulação](../../figures/interface/simulador_nominal_pi.png)

## Como executar

Na raiz do repositório, com o ambiente do projeto:

```bash
.venv/bin/python -m pip install -e '.[interface]'        # só é preciso se o Python não tiver tkinter
.venv/bin/python -m controle_cpu.interface               # PI, cenário nominal (padrão)
.venv/bin/python -m controle_cpu.interface --controlador pid
.venv/bin/python -m controle_cpu.interface --cenario saturacao
.venv/bin/python -m controle_cpu.interface --cenario saturacao --sem-antiwindup
.venv/bin/python -m controle_cpu.interface --cenario queda
```

No Windows e no macOS, o Python oficial já traz o tkinter e a janela abre sem instalar nada além do projeto. No Linux sem tkinter, a dependência opcional `interface` instala o PyQt6. O comando `controle-cpu-interface` equivale a `python -m controle_cpu.interface`.

**Teclas durante a simulação:** espaço pausa e continua · `R` reinicia · `+` e `−` dobram ou reduzem pela metade a velocidade · `C` alterna PI/PID · `A` liga ou desliga o anti-windup · `1`, `2` e `3` trocam o cenário. Trocar controlador, anti-windup ou cenário reinicia a simulação.

Para encerrar, feche a janela ou pressione `Ctrl+C` no terminal. A animação é interrompida e a janela fecha sem mostrar traceback.

**Sem janela (reserva para a apresentação):**

```bash
.venv/bin/python -m controle_cpu.interface --velocidade 3 --salvar simulacao.mp4   # vídeo (requer ffmpeg; .gif também funciona)
.venv/bin/python -m controle_cpu.interface --quadro 60 --salvar quadro.png         # quadro em t = 60 s
```

## Leitura em datashow

A interface usa proporção 16:9 e quadro de 1760 × 990 pixels para apresentação. Textos pequenos, legendas, valores, requisitos e controles foram ampliados para pelo menos 12 pontos; os rótulos longos foram encurtados na tela sem alterar as métricas. Maximize a janela antes de projetar e confira os valores de CPU, limites e requisitos no cenário nominal e nos cenários de saturação.

## Como a animação acompanha o Python

A cada quadro, o simulador [`SimuladorTempoReal`](../../src/controle_cpu/interface/simulador.py) avança no tempo real multiplicado pela velocidade (padrão 2×, ou seja, 45 s para os 90 s simulados). Em cada período `Ts = 0,1 s`:

1. o controlador discreto calcula o limite desejado a partir da CPU medida;
2. o limite é saturado em [300, 1.200] e arredondado para inteiro;
3. a planta é integrada exatamente por `Ts`.

Todos os elementos da tela (painel de variáveis, fluxo de requisições, medidor de admissão, gráfico de CPU, gráficos e requisitos) são redesenhados a partir desse estado. Não há curva pré-calculada: o controlador roda passo a passo enquanto a animação acontece. O teste `tests/test_interface.py` confere, amostra por amostra, que o resultado é idêntico ao de `simulate_constrained`, usado na tabela do item 25.

Os controladores são os adotados no trabalho teórico: **PI** `Kp = 24`, `Ki = 6,4` (recomendado no item 27) e **PID** `Kp = 26`, `Ki = 7,2`, `Kd = 10`, `Tf = 1,25 s`. Ambos usam integração condicional como anti-windup.

## Requisitos do laboratório e onde são atendidos

| Requisito do enunciado | Onde aparece na tela |
|---|---|
| Variáveis de interesse no canto superior esquerdo, atualizadas continuamente | Painel 1: `t`, CPU medida, referência, erro, carga extra `d`, limite desejado, `L_s` solicitado, `L_ef` efetivo, `u` e estado de saturação; cronômetro de 0 a 90 s com a marca da perturbação |
| Representação visual animada do sistema | Painel 2: usuários enviando requisições (círculos que andam mais rápido quando o limite efetivo sobe), medidor da admissão com `L_ef` e o marcador ▼ de `L_s`, e o gráfico de CPU no estilo do Gerenciador de Tarefas (linha com área preenchida, grade azul que se move, últimos 60 s rolando da direita para a esquerda) |
| Perturbação representada e animada | Faixa de alerta que muda de verde para vermelho em t = 45 s; requisições pesadas como círculos vermelhos maiores; o pico causado pela carga extra aparece no gráfico de CPU |
| Equação do controlador como imagem estática, no formato `C(s) = K_P + K_I/s + K_D s` | Painel 4: forma geral e forma com os valores do controlador em uso, com unidades. No PID, a nota indica a derivada filtrada usada na implementação |
| Gráficos da variável controlada e da manipulada, com grandezas, unidades e referências | Painel 5: CPU (%) com a referência e a faixa de ±2%. Painel 6: limite de concorrência (requisições), com o desejado antes da saturação, o solicitado e o efetivo |
| Saturação implementada e representada | Zonas hachuradas acima de 1.200 e abaixo de 300; curva tracejada do limite desejado ultrapassando a faixa; pontos vermelhos nos instantes saturados; contorno vermelho e aviso "SATURADO" na admissão |
| Retângulo de requisitos: subida, acomodação, sobressinal, erro em regime e recuperação | Painel 7: meta, valor medido e status (aguardando, em avaliação, atende, não atende), atualizados durante a simulação |

**Convenções dos requisitos.** Subida (10–90%), acomodação (faixa de 2%), sobressinal e erro em regime são avaliados em [0, 45) s, com as mesmas funções da tabela do item 25; por isso os valores finais da tela coincidem com os do relatório. Um requisito é reprovado assim que a violação fica inevitável (por exemplo, sobressinal acima de 10%) e aprovado quando o valor fica definido. A **recuperação** é o tempo, após 45 s, até a CPU voltar em definitivo à faixa de ±2% da variação de referência; só é confirmada ao fim da simulação. O enunciado não fixa uma meta para ela, e o grupo adotou **18 s**, a mesma da acomodação, como já previa o design congelado.

## Cenários

| Tecla | Cenário | O que demonstra | PI (com anti-windup) |
|---|---|---|---|
| 1 | **Nominal**: 40% → 65%, +8 pp em 45 s | O cenário do enunciado; nenhum limite é atingido (677 a 1.076 requisições) | atende tudo: subida 5,65 s, acomodação 8,55 s, sobressinal 1,47%, recuperação 7,54 s |
| 2 | **Saturação no máximo**: 40% → 74%, +8 pp em 45 s | O regime exige `L_s = 1.150`, e o transitório pede mais que 1.200: o limite satura | atende tudo; sem anti-windup (tecla `A`), o desejado chega a ~1.390 e a acomodação estoura (25,7 s) |
| 3 | **Saturação no mínimo**: 40% → 65%, +24 pp em 45 s | A carga extra exige reduzir o limite abaixo de 300: satura no mínimo | atende tudo (recuperação 15,6 s); sem anti-windup, a recuperação vai a ~32 s e reprova |

O cenário 2 com e sem anti-windup é a demonstração mais clara de saturação e windup:

| Com integração condicional | Sem anti-windup |
|---|---|
| ![](../../figures/interface/simulador_saturacao_pi.png) | ![](../../figures/interface/simulador_windup_pi.png) |

Instante logo após a perturbação, com as requisições pesadas e o pico no gráfico de CPU:

![Perturbação em andamento](../../figures/interface/simulador_perturbacao_pi.png)

PID no cenário de saturação no mínimo:

![PID com saturação no limite inferior](../../figures/interface/simulador_queda_pid.png)

## Roteiro sugerido para a apresentação (10 min)

1. **Cenário nominal com PI** (tecla `1`, velocidade 2×): apresentar as áreas da tela, a subida, os requisitos sendo aprovados e a perturbação em 45 s (faixa vermelha, requisições pesadas, pico no gráfico de CPU, recuperação).
2. **Tecla `C`**: mesmo cenário com o PID, mostrando que o resultado é praticamente igual (conclusão do item 27).
3. **Tecla `2`**: saturação no máximo; apontar o limite desejado acima de 1.200, as zonas hachuradas e o aviso na admissão.
4. **Tecla `A`**: o mesmo sem anti-windup; a acomodação passa a reprovar por windup.
5. **Tecla `3`**: saturação no mínimo após uma perturbação grande.

Use `+` para acelerar trechos sem eventos e espaço para pausar ao explicar.

## Limitações

- O modelo é o mesmo do trabalho teórico: didático, hipotético e linear dentro da faixa de atuação. A animação do fluxo de requisições é ilustrativa; só os números do painel e dos gráficos vêm do modelo.
- A janela usa matplotlib com blitting. Em computadores lentos a animação fica menos fluida, mas o tempo simulado continua sincronizado com o relógio.
