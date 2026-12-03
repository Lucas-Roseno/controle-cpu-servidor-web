# Controle da utilização de CPU em servidor web

Projeto didático do [Tema 4 de Teoria de Controle](docs/enunciados/Tema_4_Modelagem_e_Controle_CPU.txt), complementado pelo [trabalho de Laboratório](docs/enunciados/LTC_Trabalho_Grafico.pdf). A parte teórica reúne a modelagem, a análise proporcional, os controladores P, PI, PD e PID, a comparação e a conclusão. O [relatório teórico em PDF](docs/relatorio_teoria.pdf) e sua [fonte editável](docs/relatorio_teoria.md) estão disponíveis. Os parâmetros são hipotéticos e não representam medições de um servidor real.

## Enunciados e critérios de entrega

Este repositório atende aos trabalhos complementares de **Teoria de Controle** e **Laboratório de Teoria de Controle**. Consulte o [roteiro dos requisitos](docs/requisitos_trabalhos.md) antes de desenvolver ou revisar qualquer parte. Os enunciados originais estão preservados em [`docs/enunciados/`](docs/enunciados/): o [Tema 4 teórico](docs/enunciados/Tema_4_Modelagem_e_Controle_CPU.txt) e o [trabalho gráfico de laboratório](docs/enunciados/LTC_Trabalho_Grafico.pdf). O laboratório exige uma interface animada conectada à simulação, com gráficos, saturação e avaliação de desempenho: o [design congelado](docs/interface/design_congelado.md) foi a primeira entrega e o [simulador gráfico](docs/interface/simulador.md) é a entrega final.

## Objetivo

Modelar a variação da CPU em torno de 40% de utilização e limite nominal de 300 requisições concorrentes. A referência do estudo é 65%. Os controladores ajustam o incremento solicitado do limite de concorrência. A planta tem duas etapas de primeira ordem com constantes de tempo 2 s e 3 s e ganho estático de 0,04 ponto percentual por requisição.

## Início rápido

Requer Python 3.10 ou superior. Na raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m controle_cpu.demo
```

A demonstração gera `figures/resposta_planta_aberta.png`. Ela usa um comando aberto de 625 requisições incrementais, equivalente a limite solicitado de 925, e soma a perturbação de +8 pontos percentuais na saída a partir de 45 s. Por ser malha aberta, a figura **não** demonstra rejeição da perturbação.

Os cálculos e as unidades estão em [docs/modelagem.md](docs/modelagem.md). O [diagrama SVG horizontal](figures/diagrama_blocos.svg) pode ser inserido no relatório; a [versão PNG](figures/diagrama_blocos.png) serve para prévia e compartilhamento. O desenho tradicional, com somadores circulares e realimentação, é gerado por `scripts/render_diagrama.py`. A [versão Mermaid](docs/diagrama_blocos.mmd) documenta a mesma topologia em texto.

## Simulador gráfico (Laboratório)

```bash
.venv/bin/python -m pip install -e '.[interface]'   # só se o Python não tiver tkinter (Linux)
.venv/bin/python -m controle_cpu.interface          # PI no cenário nominal
```

Teclas: espaço pausa · `R` reinicia · `+`/`−` velocidade · `C` PI/PID · `A` anti-windup · `1`/`2`/`3` cenário. Detalhes, cenários de saturação e roteiro da apresentação em [docs/interface/simulador.md](docs/interface/simulador.md).

![Simulador gráfico](figures/interface/simulador_nominal_pi.png)

## Interface comum para os colegas

```python
from controle_cpu import ModelParameters, make_time_grid, simulate_open_loop, step_signal

p = ModelParameters()
t = make_time_grid(p, sample_s=0.1)
u = step_signal(t, p.equilibrium_command_requests)
d = step_signal(t, p.disturbance_pp, p.disturbance_start_s)
result = simulate_open_loop(t, u, d, p)
```

`u` é o **incremento solicitado** em requisições; o estado intermediário é o incremento **efetivo** após a admissão. O simulador aceita um valor de `u` por amostra e o mantém constante até a próxima. Não satura nem arredonda o comando: isso permite comparar o modelo linear com os cenários restritos das próximas partes. O resultado inclui saídas incremental e absoluta, perturbação, referência e limites solicitado e efetivo.

O contrato para integração dos controladores está em [docs/integracao.md](docs/integracao.md). Quem desenvolver P, PI, PD ou PID deve usar os mesmos parâmetros e documentar eventuais alterações no simulador.

## Estrutura

- `docs/modelagem.md`: texto técnico dos itens 1–5.
- `docs/diagrama_blocos.mmd`, `figures/diagrama_blocos.svg` e `.png`: diagrama da malha e da planta.
- `scripts/render_diagrama.py`: fonte reproduzível das figuras oficiais.
- `src/controle_cpu/model.py`: parâmetros, função de transferência e simulação aberta.
- `src/controle_cpu/demo.py`: figura de referência da planta.
- `docs/integracao.md`: cenário e convenções compartilhados.
- `src/controle_cpu/controllers/`: implementações e análises de P, PI, PD e PID.
- `docs/controladores/`: projeto matemático e resultados de cada controlador entregue.
- `resultados/` e `docs/tabela_comparativa.md`: resultados numéricos e tabela dos itens disponíveis.
- `src/controle_cpu/graficos_comparativos.py`: gráficos comparativos dos controladores disponíveis.
- `docs/conclusao_teoria.md`: comparação justificada dos itens 25–27.
- `docs/relatorio_teoria.md` e `.pdf`: relatório consolidado da disciplina teórica.
- `src/controle_cpu/interface/` e `docs/interface/simulador.md`: simulador gráfico animado do Laboratório.

Para reproduzir os resultados teóricos de PID, tabela e gráficos dos quatro controladores:

```bash
PYTHONPATH=src python3 -m controle_cpu.controllers.pid_analise
PYTHONPATH=src python3 -m controle_cpu.comparacao
PYTHONPATH=src python3 -m controle_cpu.graficos_comparativos
```

Responsabilidades do grupo: Lucas Roseno (modelagem e integração), João Marcelo (P), Ahmed (PI e tabela), Luiz Fernando (PD e gráficos) e Arthur Santana (PID e conclusão atribuídos). A seção PID e a conclusão foram completadas nesta entrega a pedido de Lucas. A interface animada do laboratório está em `src/controle_cpu/interface/`.

## Boas práticas de Git para o grupo

Depois que o repositório estiver no GitHub, usem um fluxo simples: **uma branch por parte, arquivos separados e revisão antes de integrar à `main`**.

1. Cada integrante cria sua branch a partir da `main` atualizada: `integrante-2-p`, `integrante-3-pi`, `integrante-4-pd` ou `integrante-5-pid`. Usem nomes descritivos semelhantes para tarefas extras.
2. Cada um escreve sua implementação, texto e figuras em arquivos próprios. Por exemplo: `src/controle_cpu/controllers/pi.py`, `docs/controladores/pi.md` e `figures/pi/`. Não usem o mesmo nome de arquivo de figura para controladores diferentes.
3. As mudanças na **base comum** passam por pull request (PR) para `main` e revisão do Integrante 1 antes do merge. Isso inclui `src/controle_cpu/model.py`, `src/controle_cpu/__init__.py`, `docs/integracao.md`, `pyproject.toml`, `README.md` e o diagrama oficial. Expliquem no PR se a mudança altera unidades, sinais, parâmetros ou a interface usada pelos colegas.
4. Entreguem cada parte por PR, com escopo pequeno e descrição do que foi feito. Não façam commit diretamente na `main` nem usem `push --force` nela. O Integrante 1 integra um PR de cada vez e avisa o grupo quando a `main` mudar.
5. Antes de abrir ou atualizar um PR, tragam a `main` mais recente para a própria branch, resolvam possíveis conflitos ali e executem a parte que modificaram. Se um arquivo comum precisar mudar, combinem primeiro a interface com quem depende dela.

Exemplo de início, **após configurar o remoto `origin`**:

```bash
git switch main
git pull --ff-only origin main
git switch -c integrante-3-pi
# Trabalhe nos arquivos do PI e faça commits na sua branch.
git push -u origin integrante-3-pi
```

Ao concluir, abram um PR da branch para `main`. O arquivo [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) fornece este modelo simples de descrição:

```markdown
## O que este PR entrega?
Descreva a parte do projeto e os itens do roteiro atendidos.

## O que mudou?
- Código, equações, texto e figuras adicionados ou alterados.
- Arquivos da base comum modificados, se houver.

## Por que integrar?
Explique como a mudança atende ao enunciado e o que os colegas poderão usar depois do merge.

## Como foi conferido?
Informe os comandos executados e os resultados. Se não foi possível conferir algo, diga o que falta.
```
