# Design congelado da interface — Laboratório (entrega de 24/11/2026)

> Entrega já concluída e mantida como registro. A versão final animada está em [simulador.md](simulador.md); ela resolve os pontos em aberto listados no fim desta página (meta de recuperação de 18 s, cenários de saturação e escolha do PI, agora com `Kp = 24` e `Ki = 6,4`).

![Design congelado](../../figures/interface/design_congelado.png)

Imagem estática de planejamento, sem animação e sem ligação com o backend. Ela é gerada por `scripts/render_design_congelado.py`. Os números exibidos formam um quadro de exemplo em **t = 60 s**, tirado da simulação do PI adotado (`C(s) = 22 + 6,6/s`). As marcações roxas numeradas são anotações do design e não fazem parte da interface.

## Áreas da tela

| # | Área | Conteúdo | Na versão final |
|---|---|---|---|
| 1 | Variáveis de interesse (canto superior esquerdo) | `t`, CPU medida, referência, erro `e = r − z`, carga extra `d`, limite solicitado `L_s`, limite efetivo `L_ef`, `u = L_s − 300` e estado de saturação. Abaixo, um cronômetro de 0 a 90 s com marca da perturbação em 45 s | Valores atualizados a cada passo da simulação |
| 2 | Representação do sistema | Usuários → requisições HTTP (círculos) → admissão (barra com `L_ef` e marcador ▼ de `L_s`, limites 300 e 1.200) → "Uso da CPU do servidor" em barras, como num gerenciador de tarefas, com referência de 65% | Círculos percorrem o fluxo; barras novas entram a cada segundo |
| 3 | Perturbação | Faixa de alerta a partir de t = 45 s. Requisições pesadas aparecem como círculos vermelhos maiores, e a parte vermelha nas barras da CPU mostra os +8 pp | Alerta aparece em 45 s; proporção de círculos vermelhos e parte vermelha das barras animadas |
| 4 | Equação do controlador | `C(s) = K_P + K_I/s + K_D·s` e, com valores, `C(s) = 22 + 6,6/s + 0·s` (`K_P = 22 req/pp`, `K_I = 6,6 req/(pp·s)`, `K_D = 0`) | Imagem estática |
| 5 | Variável controlada | CPU medida (%) × tempo, referência de 65% com faixa ± 0,5% e marca da perturbação | Curva cresce com o tempo; cursor em t atual |
| 6 | Variável manipulada | `L_s` solicitado (após saturação) e `L_ef` efetivo × tempo, com **zonas de saturação** hachuradas acima de 1.200 e abaixo de 300 | Curvas crescem com o tempo; saturação destacada quando ocorrer |
| 7 | Requisitos | Tempo de subida, tempo de acomodação, sobressinal máximo, erro em regime e recuperação da perturbação: meta, valor medido e status | Status muda de "em avaliação" para "atende" ou "não atende" durante a simulação |

## Pontos a definir pelo grupo até a entrega final

- **Meta de recuperação da perturbação.** O enunciado teórico não fixa um valor. O design propõe voltar a 65 ± 0,5% em até 18 s após t = 45 s, a mesma meta do tempo de acomodação. O PI recupera em 7,46 s.
- **Demonstração da saturação.** O PI adotado não satura no cenário nominal: o limite fica entre 678 e 1.074 requisições. Como o laboratório exige demonstrar a saturação, a versão final precisa de um cenário adicional que a provoque, mantendo a mesma equação. Opções: perturbação maior (acima de cerca de 22 pp, o limite inferior de 300 é atingido) ou uma variação de referência maior.
- **Controlador final.** O design usa o PI. Se o grupo escolher o PID no item 27, basta trocar os valores da equação.
