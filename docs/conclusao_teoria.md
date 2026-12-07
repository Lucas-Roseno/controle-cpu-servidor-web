# Comparação e conclusão (itens 25 a 27)

Integrantes: Lucas Roseno (modelagem e integração), João Marcelo (P), Ahmed Hachem (PI e tabela), Luiz Fernando (PD e gráficos) e Arthur Santana (PID e conclusão). Os parâmetros da planta vêm do enunciado didático da disciplina e não representam medições de um servidor real.

## 25. Comparação numérica

A [tabela completa](tabela_comparativa.md) consolida os quatro controladores sob o mesmo cenário de teste: saída partindo de 40% para a referência de 65% (+25 pp), perturbação aditiva de +8 pp na saída em $t = 45\text{ s}$ e janela total de $90\text{ s}$. Vale lembrar que $t_r$, $t_s$ e $M_p$ são calculados sobre o valor final atingido pela própria malha antes de $45\text{ s}$; por conta disso, tempos baixos no P e no PD significam apenas que eles estacionam rápido em seus patamares abaixo da meta, e não que chegaram aos 65%. Os dados do modelo linear sem restrições e da simulação discreta com saturação e arredondamento estão separados em `tabela_comparativa.md`.

Resumo da simulação com restrições ($T_s = 0{,}1\text{ s}$, saturação em 300 a 1.200 requisições e arredondamento para inteiro):

| Controlador | Ganhos adotados | $t_r$ (s) | $t_s$ (s) | $M_p$ (%) | Erro de referência (pp) | MF (linear) | Limite máx. aplicado | Recuperação após 45 s |
|---|---|---:|---:|---:|---:|---|---:|---|
| P | $K_p = 20$ | 4,21 | 10,29 | 2,62 | 13,88 | indefinida (sem cruz. 0 dB) | 800 | não retorna |
| PI | $K_p = 24$; $K_i = 6{,}4$ | 5,65 | 8,55 | 1,47 | $\approx 0$ | 69,6° | 1.076 | 7,54 s |
| PD | $K_p = 12$; $T_d = 1{,}5$; $N = 1$ | 3,66 | 5,65 | 1,03 | 16,88 | indefinida (sem cruz. 0 dB) | 881 | não retorna |
| PID | $K_p = 26$; $K_i = 7{,}2$; $K_d = 10$; $T_f = 1{,}25$ | 5,41 | 8,20 | 1,85 | $\approx 0$ | 70,7° | 1.146 | 7,13 s |

Mesmo apresentando subidas rápidas e pouco sobressinal, tanto o P quanto o PD falham com folga na meta de erro em regime ($\le 1\text{ pp}$), justamente por não possuírem ação integral. Já o PI e o PID cumprem todos os itens de `a` a `f`, zerando o erro estacionário na referência e eliminando o efeito permanente da carga extra. Nenhum dos quatro impede o salto instantâneo de +8 pp em $t = 45\text{ s}$ porque a perturbação entra diretamente na saída da planta. As margens de ganho e de fase informadas referem-se sempre ao sistema linear contínuo.

## 26. Respostas temporais sobrepostas

As figuras de [resposta temporal e esforço](../figures/comparacao/resposta_comparacao.png), [detalhe da perturbação](../figures/comparacao/perturbacao_comparacao.png) e [barras de métricas](../figures/comparacao/metricas_comparacao.png) foram geradas a partir da rotina comum `simular_adotado` de cada módulo. Nelas fica visível como o P (em 51,1%) e o PD (em 48,1%) estacionam bem abaixo da linha de 65% e não conseguem retornar depois do degrau de perturbação, enquanto as curvas do PI e do PID praticamente se sobrepõem tanto na subida inicial quanto na recuperação após $t = 45\text{ s}$. No gráfico do atuador, todos os quatro projetos operam dentro da janela de 300 a 1.200 requisições para a manobra nominal estudada.

## 27. Escolha do controlador

Entre os controladores avaliados, escolhemos o **PI com anti-windup por integração condicional** ($K_p = 24\text{ req/pp}$ e $K_i = 6{,}4\text{ req/(pp}\cdot\text{s)}$) como melhor solução para o problema proposto:

1. Cumpre todas as metas do roteiro com boa margem: tempo de acomodação de $8{,}55\text{ s}$ (frente ao teto de $18\text{ s}$), sobressinal de $1{,}47\%$ (limite de $10\%$), erro estacionário nulo, margem de fase de $69{,}6^\circ$ e pico de atuação em 1.076 requisições, deixando 124 requisições de folga até o limite superior.
2. Na planta estudada, adicionar o termo derivativo traz pouca vantagem prática. Como o regime em 65% já consome 625 das 900 requisições incrementais disponíveis, pela própria integral de convolução da planta nenhum sinal limitado a $u \le 900$ consegue levar a saída à faixa de $\pm 2\%$ antes de $5{,}85\text{ s}$ (ver cálculo na [seção do PID](controladores/pid.md)). Além disso, para não estourar o teto de 1.200 requisições logo no salto inicial do degrau, o filtro derivativo precisa limitar $C(\infty) \le 36\text{ req/pp}$, o que restringe o avanço de fase máximo da parcela derivativa a menos de $10^\circ$.
3. Na comparação direta com o PI, o PID filtrado reduz a acomodação em apenas $0{,}35\text{ s}$ e a recuperação da perturbação em $0{,}41\text{ s}$. Em troca, pede 70 requisições a mais de pico no atuador, apresenta sobressinal ligeiramente maior ($1{,}85\%$ contra $1{,}47\%$), amplifica cerca de $40\%$ mais um eventual ruído de medição e exige ajustar quatro parâmetros em vez de dois.
4. Do ponto de vista de implementação, o PI é mais enxuto, dispensa o filtro derivativo discreto e é naturalmente menos sensível a oscilações na leitura de CPU, mantendo a mesma proteção simples contra windup.

O PID projetado também atende integralmente aos requisitos e seria uma opção interessante caso o servidor tivesse uma faixa maior de concorrência acima do ponto de operação, permitindo usar um filtro mais rápido sem saturar no primeiro instante. Já os controladores P e PD ficam descartados para seguimento de referência neste cenário por deixarem erros permanentes elevados (13,88 pp e 16,88 pp). Por se tratar de um modelo linearizado com parâmetros didáticos, qualquer aplicação num servidor web real passaria primeiro por ensaios de identificação da planta e testes com ruído e atraso de amostragem.

## Comandos para reproduzir os resultados

```bash
.venv/bin/python -m controle_cpu.controllers.pi_analise
.venv/bin/python -m controle_cpu.controllers.pid_analise
.venv/bin/python -m controle_cpu.comparacao
.venv/bin/python -m controle_cpu.graficos_comparativos
.venv/bin/python -m pytest -q
```
