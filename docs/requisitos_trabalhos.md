# Requisitos dos trabalhos de Teoria e Laboratório de Controle

Este roteiro organiza os dois enunciados recebidos para o **Tema 4: controle da utilização de CPU em servidor web**. Ele não substitui os originais: [enunciado teórico](enunciados/Tema_4_Modelagem_e_Controle_CPU.txt) e [enunciado do laboratório](enunciados/LTC_Trabalho_Grafico.pdf). Em caso de dúvida, confira o texto original. Os números entre parênteses abaixo são os itens do enunciado teórico.

## Modelo e cenário comum

- Ponto nominal: 300 requisições concorrentes e CPU em 40%; referência: 65%, ou +25 pontos percentuais (pp). Entrada `u` é o incremento solicitado do limite, em requisições; saída `y` é o incremento da CPU, em pp.
- Planta didática: duas etapas de primeira ordem em cascata, com constantes de tempo 2 s e 3 s e ganho estático de 0,04 pp/requisição. Parâmetros hipotéticos, sem identificação experimental.
- Limite de concorrência: 300 a 1.200 requisições, portanto `0 ≤ u ≤ 900`; atuação contínua só na aproximação de projeto e inteira na implementação.
- Perturbação aditiva **na saída da planta**: +8 pp a partir de 45 s até o fim da simulação, em 90 s. Variáveis incrementais começam em zero. Medição inicial ideal, sem atraso ou ruído; o modelo linear não inclui saturação da CPU.

## Teoria de Controle

| Itens | Evidência exigida |
| --- | --- |
| 1–5 | Diagrama de blocos, variáveis e unidades, equações das duas etapas, equação diferencial de segunda ordem, `G(s)`, polos, zeros, frequência natural, amortecimento e classificação do degrau. |
| 6–10 | Malha fechada com controlador P, equação característica, Routh-Hurwitz, possibilidade de resposta não oscilatória, efeito de `K`, erro permanente e rejeição de perturbação sustentada. |
| 11–15 | LGR da planta, ramos e trajetória, polos para pelo menos três `K > 0`, relação com estabilidade e rapidez, limites da sintonia apenas proporcional. |
| 16–24 | Projeto **P, PI, PD e PID**; função de transferência e ganhos justificados de cada um; LGR e polos; degrau de +25 pp e métricas também em CPU absoluta; Bode e margens quando definidas; limite solicitado, saturação e arredondamento; rejeição da perturbação; prova matemática e simulações de limitações. |
| 25–27 | Tabela dos quatro controladores com ganhos, estabilidade, métricas, margens e limite máximo solicitado; respostas temporais no mesmo gráfico com referência de 65%; comparação, atendimento aos requisitos e escolha justificada. |

Metas do item 16: subida de 10% a 90% `≤ 8 s`; acomodação na faixa de 2% `≤ 18 s`; sobressinal `≤ 10%`; erro permanente para a referência `≤ 1 pp`; margem de fase preferencialmente `≥ 45°`; limite de concorrência entre 300 e 1.200 requisições.

Para PD e PID, usar relações entre polos desejados e requisitos transitórios; para PID, considerar alocação de polos de terceira ordem. Avaliar saturação, *windup* integral e filtragem da ação derivativa. Separar resultados lineares dos resultados com restrições e marcar métricas inaplicáveis em configurações instáveis. O relatório técnico deve incluir cálculos, diagramas, funções de transferência, estabilidade, LGR, Bode, respostas, tabela, discussão e códigos MATLAB ou Python.

## Laboratório de Teoria de Controle

O PDF especifica uma interface gráfica que complementa o mesmo tema. Os itens abaixo são **requisitos da interface**, salvo onde se indica sugestão.

| Área | Evidência exigida |
| --- | --- |
| Variáveis | Valores de interesse no canto superior esquerdo, atualizados continuamente durante a simulação. |
| Representação | Desenho do sistema com animação sincronizada ao código Python; perturbação também animada. A barra de CPU como em gerenciador de tarefas, com parte vermelha para carga extra, é **sugestão**, não obrigação. |
| Controlador | Área com imagem estática da equação `C(s) = K_P + K_I/s + K_D s`, exibindo os valores escolhidos. |
| Gráficos | Curvas temporais da variável controlada e da manipulada, com grandezas, unidades e referências identificadas; mostrar a saturação da variável manipulada. |
| Verificação | Área que indique atendimento ou não aos requisitos de transição e recuperação após perturbação. Na demonstração final, mostrar tempo de subida, acomodação, sobressinal, erro permanente e recuperação. |

### Entregas do laboratório

- **Design congelado (10 pontos; data indicada: 24/11/2026):** imagem fixa, sem animação nem ligação com o backend, posicionando variáveis, gráficos, equação, sistema e perturbação. O planejamento existente está em [design_congelado.md](interface/design_congelado.md).
- **Simulação final (20 pontos; data indicada: 01/12/2026):** apresentar em aula o simulador funcional e demonstrar os itens acima, inclusive a atuação da saturação; apresentação de 10 minutos. Implementação e roteiro: [simulador.md](interface/simulador.md).

O PDF pede verificação da recuperação da perturbação, mas **não fixa um tempo limite numérico** para ela. Qualquer meta adotada pelo grupo deve ser identificada como decisão do projeto, não como exigência explícita do professor.

## Estado e uso deste roteiro

Este arquivo registra requisitos, não atesta conclusão. Consulte [tabela_comparativa.md](tabela_comparativa.md), [design_congelado.md](interface/design_congelado.md) e os resultados reproduzíveis para verificar o estado de cada item. Ao implementar ou revisar uma parte, cite os itens pertinentes, atualize a documentação e confira o cenário linear e o cenário com restrições quando aplicável.
