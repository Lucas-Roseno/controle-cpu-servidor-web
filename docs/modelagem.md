# Modelagem da utilização de CPU — itens 1 a 5

## 1. Sistema e diagrama de blocos

O servidor web recebe requisições HTTP. O mecanismo de admissão ajusta o limite de requisições concorrentes para influenciar a carga computacional e, portanto, a utilização média de CPU. A [figura vetorial](../figures/diagrama_blocos.svg) mostra a malha projetada para uso posterior pelos controladores. O controlador aparece como `C(s)` genérico; a modelagem dos itens 1–5 considera somente a planta, com a malha aberta.

Na malha, a referência absoluta de 65% é convertida em incremento de 25 pontos percentuais. A medição ideal da CPU é devolvida com realimentação negativa. O comando incremental passa pela dinâmica de admissão e pela dinâmica da CPU. A perturbação `d(t)` entra **depois das duas etapas**, como soma aditiva na saída. Não há atrasos adicionais ou ruído no modelo inicial.

## 2. Ponto nominal, variáveis e unidades

| Símbolo | Significado | Unidade |
|---|---|---|
| `L₀ = 300` | Limite nominal de concorrência | requisições |
| `CPU₀ = 40` | Utilização nominal da CPU | % |
| `u(t)` | Incremento **solicitado** do limite, relativo a `L₀` | requisições |
| `x(t)` | Incremento **efetivo** do limite após a dinâmica de admissão | requisições |
| `y(t)` | Incremento da utilização da CPU devido à planta | pontos percentuais (pp) |
| `d(t)` | Perturbação externa aditiva na utilização | pp |
| `z(t) = y(t) + d(t)` | Incremento de CPU medido | pp |
| `L_s(t) = 300 + u(t)` | Limite total solicitado | requisições |
| `L_e(t) = 300 + x(t)` | Limite efetivo representado pelo modelo | requisições |
| `CPU(t) = 40 + z(t)` | Utilização absoluta medida | % |
| `r = 65 - 40 = 25` | Referência incremental | pp |

No modelo linear, `u` é uma variável contínua para análise. Na atuação real, o limite solicitado deve ser inteiro e permanecer entre 300 e 1.200, isto é, `0 ≤ u ≤ 900`. O modelo é construído em torno do ponto nominal porque o ganho de 0,04 pp/requisição e as constantes de tempo são aproximações locais. Não se afirma que sejam válidos para qualquer carga ou sobrecarga.

Para a análise de transferência, as condições iniciais incrementais são `x(0)=0` e `y(0)=0`. O valor nominal já está incorporado em `L₀` e `CPU₀`, portanto não entra nas equações incrementais.

## 3. Equações de primeira ordem

A admissão tem constante de tempo `τ₁ = 2 s`:

```text
2 dx/dt + x = u .
```

Ambos `x` e `u` estão em requisições; `2 dx/dt` também está em requisições. O ganho estático desta etapa é unitário.

A resposta da CPU tem constante de tempo `τ₂ = 3 s` e ganho `k = 0,04 pp/requisição`:

```text
3 dy/dt + y = 0,04 x .
```

Cada termo está em pontos percentuais. A saída medida é `z = y + d`, e a equação de `y` descreve apenas a parcela causada pelo limite de concorrência.

## 4. Equação de segunda ordem

Da segunda equação, `x = (3 y' + y)/0,04`. Ao derivar e substituir na primeira:

```text
2 (3 y'' + y')/0,04 + (3 y' + y)/0,04 = u
6 y'' + 5 y' + y = 0,04 u .
```

Esta equação relaciona `u` com `y` **sem a perturbação**. Se for necessário trabalhar com a saída medida `z`, a perturbação deve ser representada separadamente em `z=y+d`; não se deve aplicar a mesma equação homogênea a `z` como se `d` atravessasse a planta.

## 5. Função de transferência e resposta ao degrau

Com condições iniciais nulas, as duas etapas dão:

```text
X(s)/U(s) = 1/(2s+1)
Y(s)/X(s) = 0,04/(3s+1)
G(s) = Y(s)/U(s) = 0,04/[(2s+1)(3s+1)]
     = 0,04/(6s²+5s+1).
```

O ganho estático é `G(0)=0,04 pp/requisição`. Os polos são `s₁=-1/2=-0,5 s⁻¹` e `s₂=-1/3≈-0,3333 s⁻¹`. Não há zeros finitos. Dividindo o denominador por 6 e comparando com `s²+2ζωₙs+ωₙ²`:

```text
ωₙ = 1/√6 ≈ 0,4082 rad/s
ζ = 5/(2√6) ≈ 1,0206.
```

Como `ζ>1` e ambos os polos são reais negativos, a resposta ao degrau positivo é **superamortecida, estável e sem oscilação**. Para um degrau constante `u=U₀` aplicado em `t=0`, com `d=0`:

```text
y(t) = 0,04 U₀ [1 + 2 exp(-t/2) - 3 exp(-t/3)], t ≥ 0.
```

O valor final é `0,04 U₀` pp. Um incremento `U₀=25/0,04=625` requisições produziria 25 pp em regime permanente sem perturbação, levando a CPU a 65% e o limite solicitado a 925 requisições. Esse cálculo serve de referência para a planta aberta; não define a sintonia de nenhum controlador. Com `u` mantido em 625, a perturbação sustentada de +8 pp elevaria a saída medida a 73% em regime, evidenciando a necessidade de rejeição por realimentação.

## Hipóteses e limites

Os parâmetros são **hipotéticos**, estabelecidos para análise didática. A dinâmica em duas etapas aproxima uma região de operação, com ajuste contínuo do limite, medição ideal e CPU sem saturação no modelo linear. Uma implantação real exigiria identificação experimental, consideração da discretização e avaliação de atrasos, ruído e diferentes perfis de carga.

## Fonte

- `TEMAS_PROJETO.pdf`, Tema 4, fornecido com o enunciado da atividade. Os valores deste documento vêm desse enunciado; as equações e resultados foram deduzidos a partir deles.

