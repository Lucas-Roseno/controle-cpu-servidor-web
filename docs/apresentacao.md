# Passo a passo para rodar o sistema e guia de apresentação

Este documento reúne as instruções para executar o projeto e um roteiro de apresentação do sistema (teoria + laboratório). As fontes dos comandos e dos cenários são o [README](../README.md) e [`docs/interface/simulador.md`](interface/simulador.md).

## Passo a passo para rodar o sistema

### 1. Pré-requisitos

- Python 3.10 ou superior instalado.
- No macOS e no Windows o Python oficial já traz o `tkinter`, então a janela do simulador abre sem instalar mais nada. No Linux sem `tkinter`, instale o extra `[interface]` (PyQt6).
- `ffmpeg` é necessário apenas para salvar vídeo `.mp4` como reserva da apresentação.

### 2. Preparar o ambiente (primeira vez)

Na raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

Para o simulador gráfico do Laboratório, se precisar do extra:

```bash
.venv/bin/python -m pip install -e '.[interface]'
```

### 3. Gerar a figura de referência (parte teórica)

```bash
.venv/bin/python -m controle_cpu.demo
```

Saída em `figures/resposta_planta_aberta.png`. É a resposta em malha aberta, útil para comentar o modelo antes de entrar nos controladores.

### 4. Reproduzir os resultados dos controladores (teoria)

```bash
PYTHONPATH=src python3 -m controle_cpu.controllers.pid_analise
PYTHONPATH=src python3 -m controle_cpu.comparacao
PYTHONPATH=src python3 -m controle_cpu.graficos_comparativos
```

Gera a tabela comparativa e os gráficos dos quatro controladores (P, PI, PD, PID) em `resultados/` e `figures/`.

### 5. Rodar o simulador gráfico (Laboratório)

Padrão (PI, cenário nominal, 2× em tempo real):

```bash
.venv/bin/python -m controle_cpu.interface
```

Variantes úteis para a banca:

```bash
.venv/bin/python -m controle_cpu.interface --controlador pid
.venv/bin/python -m controle_cpu.interface --cenario saturacao
.venv/bin/python -m controle_cpu.interface --cenario saturacao --sem-antiwindup
.venv/bin/python -m controle_cpu.interface --cenario queda
```

Teclas ao vivo:

| Tecla | Ação |
|---|---|
| espaço | pausa e continua |
| `R` | reinicia |
| `+` / `−` | dobra ou reduz pela metade a velocidade |
| `C` | alterna PI / PID |
| `A` | liga / desliga o anti-windup |
| `1` / `2` / `3` | troca cenário (nominal, saturação no máximo, saturação no mínimo) |

A banda inferior da janela repete tudo em botões e sliders (ver a seção
[Controles interativos](#controles-interativos-banda-inferior-da-janela)).

### 6. Reservas sem janela (caso o projetor falhe)

```bash
.venv/bin/python -m controle_cpu.interface --velocidade 3 --salvar simulacao.mp4
.venv/bin/python -m controle_cpu.interface --quadro 60 --salvar quadro.png
```

Deixe o `.mp4` e um `.png` em t = 60 s prontos antes da apresentação.

---

## Parte gráfica do trabalho (Laboratório)

A janela do simulador (`python -m controle_cpu.interface`) é organizada em
sete áreas numeradas pelo enunciado do Laboratório. Toda a animação é guiada
pelo simulador em Python: a cada período `Ts = 0,1 s` o controlador calcula
o novo comando, o limite é saturado em `[300, 1.200]` e arredondado para
inteiro, e a planta é integrada por `Ts`.

### Mapa da tela

1. **Painel de variáveis + cronômetro** (canto superior esquerdo). Mostra em
   tempo real `t`, CPU medida, referência, erro, carga extra `d`, limite
   desejado, `L_s` solicitado, `L_ef` efetivo, `u = L_s − 300` e estado de
   saturação. A barra do cronômetro vai de 0 a 90 s e marca em vermelho o
   instante da perturbação (t = 45 s).
2. **Representação visual do sistema** (meio superior). Usuários enviam
   requisições (círculos azuis) para a Admissão (medidor horizontal). A
   velocidade do fluxo é proporcional a `L_ef`. Quando a perturbação está
   ativa, aparecem círculos vermelhos maiores (requisições pesadas) e o
   contorno da admissão fica vermelho com o aviso "SATURADO" quando o
   limite desejado passa de 1.200 ou cai abaixo de 300.
3. **Faixa de perturbação** (barra horizontal verde / vermelha). Verde antes
   de t = 45 s; vermelha depois, com texto `⚠ PERTURBAÇÃO ATIVA`.
4. **Equação do controlador** (canto superior direito). Mostra a forma
   geral `C(s) = K_P + K_I/s + K_D·s` e abaixo a mesma equação com os
   valores em uso, junto das unidades. Nota final informa se o anti-windup
   está ativo e, no PID, o `T_f` da derivada filtrada.
5. **Gráfico da variável controlada** (CPU %): linha azul da CPU medida,
   referência pontilhada, faixa cinza de ±2% e linha vertical tracejada em
   t = 45 s marcando a perturbação.
6. **Gráfico da variável manipulada** (limite de concorrência): tracejado
   cinza do `L desejado` (antes da saturação), laranja do `L_s` solicitado
   e verde do `L_ef` efetivo. As zonas hachuradas em vermelho acima de
   1.200 e abaixo de 300 marcam a saturação; pontos vermelhos nos instantes
   em que o desejado está fora dessas bordas.
7. **Retângulo de requisitos** (canto inferior direito). Cinco linhas com
   meta, valor medido e selo colorido (aguardando / em avaliação / atende /
   não atende). Avaliados durante a simulação.

### Controles interativos (banda inferior da janela)

Três colunas na parte de baixo. Todo botão e slider tem efeito igual ao
dos atalhos de teclado; qualquer mudança de cenário, controlador ou
ganhos reinicia a simulação (os dois sliders de referência e perturbação
também reiniciam, porque mudam as marcações estáticas dos gráficos).

**Coluna 1 — Reprodução / Cenário / Controlador**

| Botão | O que faz |
|---|---|
| `Pausar` / `Continuar` | congela a simulação (equivale ao espaço) |
| `Reiniciar` | volta para t = 0 mantendo cenário, controlador e ganhos atuais |
| `− vel.` / `+ vel.` | reduz ou dobra o tempo simulado por segundo real |
| `1 Nominal` | cenário do enunciado: referência 65%, perturbação +8 pp em 45 s |
| `2 Saturação` | referência 74% + perturbação +8 pp em 45 s (satura em 1.200) |
| `3 Queda` | referência 65% + perturbação +24 pp em 45 s (satura em 300) |
| `PI` / `PID` | troca o controlador e recarrega os ganhos adotados do trabalho teórico |
| `Anti-windup` (checkbox) | liga ou desliga a integração condicional |

**Coluna 2 — Parâmetros do cenário (sliders)**

| Slider | Faixa | O que muda |
|---|---|---|
| `Referência (%)` | 40 a 90 | utilização de CPU desejada; move a linha pontilhada e a faixa cinza de ±2% do gráfico 5 |
| `Perturbação (pp)` | −10 a +30 | magnitude do degrau de carga extra aplicado em t = 45 s |
| `Velocidade (×)` | 0,25 a 16 | tempo simulado por segundo real (não afeta a física, só a reprodução) |

**Coluna 3 — Ganhos do controlador (sliders)**

| Slider | Faixa | Unidade | Papel |
|---|---|---|---|
| `Kp` | 0,1 a 60 | req/pp | ganho proporcional: resposta imediata ao erro |
| `Ki` | 0,1 a 20 | req/(pp·s) | ganho integral: elimina erro em regime |
| `Kd` | 0,1 a 30 | req·s/pp | ganho derivativo: antecipa variações do erro (só no PID; esmaecido no modo PI) |

Os valores adotados no trabalho teórico são **PI** `Kp = 24`, `Ki = 6,4` e
**PID** `Kp = 26`, `Ki = 7,2`, `Kd = 10`, `T_f = 1,25 s`. Mexer nos
sliders é a forma de "mostrar ao vivo" o efeito de cada ganho — útil
quando a banca perguntar "o que acontece se Kp dobrar?".

### Significado de cada medição mostrada na tela

#### Painel de variáveis (canto superior esquerdo)

| Símbolo | Unidade | O que representa |
|---|---|---|
| `t` | s | tempo simulado desde o início do experimento |
| `CPU medida` | % | utilização efetiva da CPU = 40 + y + d (40% é o ponto nominal) |
| `referência r` | % | utilização desejada (set-point) do controlador |
| `erro e = r − z` | pp | diferença entre referência e saída medida, em pontos percentuais |
| `carga extra d` | pp | perturbação aditiva na saída (0 antes de 45 s, valor do slider depois) |
| `L desejado` | req | limite que o controlador calculou antes da saturação |
| `L_s solicitado` | req | limite após saturação em [300, 1.200] e arredondamento inteiro |
| `L_ef efetivo` | req | limite realmente aplicado na admissão depois da dinâmica de 1ª ordem |
| `u = L_s − 300` | req | incremento solicitado sobre o nominal (300 req é o ponto de operação) |
| `saturação` | — | `não`, `SIM (máximo 1.200)` ou `SIM (mínimo 300)` |

Convenções úteis:

- **pp** (ponto percentual) é a unidade de erro e de carga extra — subir
  "+8 pp" significa que a CPU sobe 8 unidades percentuais, não 8%
  relativos.
- **req** = requisições concorrentes admitidas. A planta transforma `u`
  em pontos percentuais com ganho estático `k = 0,04 pp/req`.
- O número do painel que aparece ao lado de "`CPU`", em azul escuro no
  estilo Gerenciador de Tarefas, é a `CPU medida` arredondada, idêntica à
  do painel de variáveis.

#### Admissão (medidor horizontal, área 2)

- **barra verde** cresce com `L_ef`: quanto maior o limite efetivo, mais
  cheio o medidor.
- **marcador laranja ▼** (`L_s`): posição do limite solicitado pelo
  controlador (depois da saturação e do arredondamento).
- **marcador cinza ▽ oco** (`L desejado`): só aparece quando o limite
  desejado ultrapassa [300, 1.200]; mostra quanto o controlador "queria"
  antes do corte.
- **contorno vermelho + "SATURADO"**: aviso de saturação ativa.

#### Gráfico da variável controlada (5)

- **linha azul (`CPU medida (%)`)**: valor instantâneo da CPU em cada t.
- **linha pontilhada cinza (`Referência`)**: set-point.
- **faixa cinza (±2%)**: critério de acomodação e de recuperação.
- **linha tracejada vermelha** em t = 45 s: instante da perturbação.
- **texto vermelho "perturbação +X pp"**: magnitude da perturbação
  prevista, igual à do slider.

#### Gráfico da variável manipulada (6)

- **linha tracejada cinza (`L desejado`)**: comando bruto do controlador,
  antes da saturação. Nos cenários com saturação, esta linha sai da
  faixa [300, 1.200].
- **linha laranja (`L_s solicitado`)**: comando após saturação e
  arredondamento para inteiro; é o que de fato é pedido à admissão.
- **linha verde (`L_ef efetivo`)**: comando depois da dinâmica de 1ª
  ordem da admissão (`τ_admissão = 2 s`); é o que entra na planta.
- **pontos vermelhos** marcam os instantes em que o limite desejado está
  fora da faixa — ou seja, os instantes de saturação.
- **zonas hachuradas vermelhas** acima de 1.200 e abaixo de 300
  delimitam as regiões onde não se pode operar.

#### Retângulo de requisitos (7)

Cada linha avalia, em tempo real, um requisito do enunciado do
Laboratório:

| Requisito | Meta adotada | Como é medido |
|---|---|---|
| Tempo de subida (10–90 %) | ≤ 8 s | tempo para a CPU ir de 10% a 90% da variação `r − 40%`, na janela [0, 45) s |
| Tempo de acomodação (2 %) | ≤ 18 s | tempo para a CPU entrar e permanecer na faixa ±2% até t = 45 s |
| Sobressinal máximo | ≤ 10 % | maior pico percentual acima da referência na janela [0, 45) s |
| Erro em regime permanente | ≤ 1 pp | `r − CPU` imediatamente antes de t = 45 s |
| Recuperação da perturbação | ≤ 18 s | tempo após t = 45 s para a CPU voltar em definitivo à faixa ±2% |

Status possíveis:

- **aguardando** (cinza): ainda não há dados para julgar.
- **em avaliação** (amarelo): valor ainda pode mudar (p. ex. recuperação
  antes do fim da simulação).
- **✓ ATENDE** (verde): valor final definido e dentro da meta.
- **✗ NÃO ATENDE** (vermelho): violação inevitável (p. ex. sobressinal já
  passou de 10%).

As funções de avaliação são as mesmas usadas na tabela comparativa do
item 25 do relatório teórico, então os números finais da tela coincidem
com os do relatório.

#### Faixa superior de estado (banner + título do cenário)

- **banner verde**: "Sem perturbação · carga extra de +X pp prevista para
  t = 45 s" — antes de 45 s.
- **banner vermelho**: "⚠ PERTURBAÇÃO ATIVA desde t = 45 s: carga por
  requisição +X pp de CPU" — depois de 45 s.
- **título à direita**: `<cenário> · <controlador> · velocidade N,N× ·
  pausado` (o "pausado" só aparece quando a simulação está congelada).

### Exportação sem janela

`--salvar` grava a animação (ou um quadro) sem abrir janela. Útil para o
material impresso e para ter plano B:

```bash
.venv/bin/python -m controle_cpu.interface --velocidade 3 --salvar simulacao.mp4
.venv/bin/python -m controle_cpu.interface --quadro 60 --salvar quadro.png
```

- `--velocidade N` muda a razão tempo simulado / tempo real do vídeo.
- `--quadro T` grava um PNG no instante `t = T` s; combine com `--salvar
  arquivo.png`.
- `--salvar arquivo.gif` grava GIF via Pillow (não precisa de `ffmpeg`).

---

## Guia de apresentação (≈10 min)

### Antes de começar

- Abra um terminal já na raiz do projeto, com o `.venv` ativo.
- Deixe aberto em outra aba: o `README.md`, o `docs/relatorio_teoria.pdf` e as figuras de `figures/interface/`.
- Teste `python -m controle_cpu.interface` cinco minutos antes — confirme que a janela abre bem no projetor e que as legendas não ficam cortadas.
- Tenha o `simulacao.mp4` pronto como plano B.

### Roteiro falado

#### 1. Contexto e objetivo (1 min)

- Dois trabalhos integrados: **Teoria de Controle** (modelagem + P, PI, PD, PID + comparação) e **Laboratório** (interface animada).
- Planta didática e hipotética: utilização de CPU em torno de 40%, limite nominal 300 requisições concorrentes, referência 65%, ganho estático 0,04 pp/req, duas constantes de tempo (2 s e 3 s).
- Reforce: o modelo é didático e não representa um servidor real.

#### 2. Modelagem (1 min)

- Mostre o diagrama em `figures/diagrama_blocos.svg` (ou `.png`).
- Explique a cadeia: comando `u` (incremento solicitado) → admissão/saturação → planta de duas etapas de primeira ordem → saída CPU, com perturbação `d` somada na saída.
- Cite a figura de malha aberta de `figures/resposta_planta_aberta.png` para comentar o comportamento sem controlador.

#### 3. Controladores e comparação (2 min)

- Abra `docs/tabela_comparativa.md` ou a seção equivalente do `relatorio_teoria.pdf`.
- Compare P, PI, PD e PID em subida, acomodação, sobressinal, erro em regime e recuperação.
- Conclusão (item 27): o **PI** é suficiente; o PID entrega resultado praticamente igual com mais complexidade.

#### 4. Simulador — cenário nominal com PI (2 min)

- Rode `python -m controle_cpu.interface` (tecla `1`, velocidade 2×).
- Dê um tour pela tela:
  - painel de variáveis (canto superior esquerdo);
  - fluxo de requisições animado;
  - medidor de admissão com `L_ef` e marcador ▼ de `L_s`;
  - gráfico de CPU estilo Gerenciador de Tarefas;
  - painel do controlador `C(s) = K_P + K_I/s + K_D s`;
  - gráficos de CPU e limite;
  - retângulo dos requisitos (subida, acomodação, sobressinal, erro, recuperação).
- Em t = 45 s aponte: faixa verde → vermelha, requisições pesadas (círculos vermelhos maiores), pico no gráfico e retorno à faixa de ±2%.

#### 5. PID no mesmo cenário (30 s)

- Tecla **C**: mostra que o resultado é praticamente idêntico — justifica a escolha do PI na conclusão.

#### 6. Saturação no máximo (1,5 min)

- Tecla **2**: cenário `40% → 74%`. Aponte o limite desejado (tracejado) ultrapassando 1.200, as zonas hachuradas, o aviso "SATURADO" na admissão e os pontos vermelhos nos instantes saturados.
- Tecla **A** (desliga anti-windup): o desejado dispara a ~1.390, a acomodação vai a ~25,7 s e **reprova**. Esse é o momento mais didático da apresentação — pause (espaço) para destacar.

#### 7. Saturação no mínimo (1 min)

- Tecla **3**: perturbação de +24 pp exige reduzir o limite abaixo de 300; o controlador satura no piso.
- Com anti-windup, recuperação ~15,6 s e todos os requisitos atendem. Sem anti-windup (**A**), recuperação ~32 s e reprova.

#### 8. Fechamento (1 min)

- Recapitule: modelo → quatro controladores → escolha do PI → simulador mostra ao vivo subida, perturbação, saturação e windup.
- Requisitos do enunciado do Laboratório atendidos (variáveis, animação, perturbação, equação do controlador, gráficos, saturação, retângulo de requisitos).
- Agradeça e abra para perguntas.

### Dicas de condução

- Use **+** para pular trechos sem evento e **espaço** para congelar na hora de explicar.
- Se a banca pedir número exato: os valores de subida, acomodação, sobressinal e recuperação exibidos na tela são os mesmos do relatório teórico (mesmas funções da tabela do item 25).
- Se perguntarem por que o anti-windup é integração condicional: é a mesma escolha do trabalho teórico, documentada em [`docs/controladores/`](controladores/).
- Plano B se a janela travar: rode o `simulacao.mp4` salvo com `--salvar`.

### Perguntas prováveis da banca

- **Por que PI e não PID?** O PID entrega desempenho praticamente igual ao PI no cenário nominal, com mais parâmetros para sintonizar e mais sensibilidade a ruído. O item 27 justifica a escolha do PI.
- **O que o anti-windup resolve?** Durante a saturação o integrador continuaria acumulando erro; a integração condicional pausa esse acúmulo e evita o sobressinal e a acomodação longa visíveis com a tecla **A** no cenário 2.
- **Os números são de um servidor real?** Não. O modelo é hipotético e didático; parâmetros, ganhos e constantes de tempo estão em `docs/modelagem.md`.
- **Como vocês validaram o simulador?** O teste `tests/test_interface.py` confere, amostra por amostra, que o resultado do simulador animado é idêntico ao de `simulate_constrained`, usado na tabela do item 25.
