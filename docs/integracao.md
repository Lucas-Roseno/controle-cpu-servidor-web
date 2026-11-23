# Convenções para integrar P, PI, PD e PID

## Parâmetros comuns

Usar `ModelParameters` como fonte única: `τ₁=2 s`, `τ₂=3 s`, `k=0,04 pp/requisição`, ponto nominal `(300 requisições, 40%)`, referência de `65%`, horizonte de `90 s` e perturbação de `+8 pp` aditiva na saída a partir de `45 s`. Condições iniciais incrementais nulas.

`make_time_grid` cria a grade padrão de 0,1 s, que inclui exatamente 45 e 90 s. Se outro período for escolhido, ele deve incluir ambos os instantes. Para comparar controladores, o grupo deve usar a mesma grade, convenção de medição e critérios de métricas.

## Sinais e unidade de controle

- Referência e saída do controlador: `r=25 pp`, `z=y+d` em pp e `e=r-z` em pp.
- Saída do controlador: `u` em **requisições incrementais solicitadas**. O limite total solicitado é `L_s=300+u`.
- Modelo linear irrestrito: usar `u` como calculado, permitindo diagnosticar esforço inviável.
- Modelo com restrições: aplicar `0≤u≤900` e, no caso inteiro, arredondar o **limite solicitado** para requisições inteiras. Informar a ordem exata das operações.
- Dinâmica de admissão: `x` em requisições incrementais, com `2x'+x=u_aplicado`.
- Saída física modelada: `CPU=40+y+d`; a perturbação não atravessa `G(s)`.

`simulate_open_loop` serve como referência da planta e recebe a série completa do comando. Para malha fechada, o controlador precisa ser recalculado conforme o estado evolui; não há como obtê-la passando antecipadamente uma série `u` arbitrária sem implementar a lei de controle. Reutilizar parâmetros e convenções, e compartilhar qualquer função de integração que venha a ser adicionada.

## Entrega para comparação

Cada controlador deve fornecer: ganhos e unidades, equação característica, polos, LGR, Bode da malha aberta compensada, margens de ganho e fase (ou motivo de não definição), séries temporais de `CPU`, `u`, `L_s` e perturbação, tempos de subida e acomodação, sobressinal, erro estacionário, concorrência máxima solicitada e análise de saturação/arredondamento. Avaliar o seguimento da referência antes da perturbação e a rejeição após `45 s` separadamente. Distinguir claramente os resultados lineares dos restritos.

Para que a tabela do item 25 use os mesmos critérios, há ferramentas comuns. `controle_cpu.malha_fechada` simula a malha linear a partir de `C(s)` e a malha discreta com saturação e limite inteiro. `controle_cpu.metricas` calcula métricas e margens. `controle_cpu.comparacao.salvar_resultado` grava `resultados/<controlador>.json`. Depois de gravar o JSON, rodem `python -m controle_cpu.comparacao` para regenerar [tabela_comparativa.md](tabela_comparativa.md). O formato de referência é `resultados/pi.json`.

## Responsabilidades de revisão

O Integrante 2 revisa esta modelagem antes da integração. O Integrante 1 reúne as seções do relatório e revisa a entrega do Integrante 3, conforme a divisão do grupo.
