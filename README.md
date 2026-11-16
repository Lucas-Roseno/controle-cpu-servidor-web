# Controle da utilização de CPU em servidor web

Projeto didático do Tema 4 de **TEMAS_PROJETO.pdf**. Esta versão implementa a responsabilidade do **Integrante 1**: itens 1–5, diagrama de blocos, modelo incremental, planta em Python e documentação para o grupo. Não representa medições de um servidor real.

## Objetivo

Modelar a variação da CPU em torno de 40% de utilização e limite nominal de 300 requisições concorrentes. A referência do estudo é 65%. O controlador, a ser implementado nas próximas partes do projeto, ajustará o incremento solicitado do limite de concorrência. A planta tem duas etapas de primeira ordem com constantes de tempo 2 s e 3 s e ganho estático de 0,04 ponto percentual por requisição.

## Início rápido

Requer Python 3.10 ou superior. Na raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m controle_cpu.demo
```

A demonstração gera `figures/resposta_planta_aberta.png`. Ela usa um comando aberto de 625 requisições incrementais, equivalente a limite solicitado de 925, e soma a perturbação de +8 pontos percentuais na saída a partir de 45 s. Por ser malha aberta, a figura **não** demonstra rejeição da perturbação.

Os cálculos e as unidades estão em [docs/modelagem.md](docs/modelagem.md). O [diagrama SVG horizontal](figures/diagrama_blocos.svg) pode ser inserido no relatório; a [versão PNG](figures/diagrama_blocos.png) serve para prévia e compartilhamento. O desenho tradicional, com somadores circulares e realimentação, é gerado por `scripts/render_diagrama.py`. A [versão Mermaid](docs/diagrama_blocos.mmd) documenta a mesma topologia em texto.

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

O relatório final, os controladores P/PI/PD/PID, LGR, Bode e a comparação serão integrados pelo grupo em etapas posteriores.
