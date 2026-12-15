# Matiz

Quantas cores de um catálogo são, na prática, a mesma? O Matiz mede a diferença entre cores do
jeito que o olho percebe, com o CIEDE2000 da ISO/CIE 11664-6, e encontra as repetidas. Com a câmera
do celular, também tira as cores dos objetos e guarda tudo por cômodo.

**[Abrir o site](https://plee47.github.io/matiz/)** · [Câmera](https://plee47.github.io/matiz/camera.html)

![Página inicial, com o teste do olho](docs/inicio.png)

## O que dá para fazer

- **Testar o olho.** São 12 pares de cores com diferença conhecida. No fim, a página mostra a partir
  de que diferença você começou a enxergar.
- **Conferir uma cor antes de cadastrar.** Ela é comparada com o catálogo inteiro e sai uma decisão:
  usar a existente, avaliar ou cadastrar.
- **Medir a redundância de um catálogo.** Quantas cores têm uma irmã, quantas sobram e qual fica no
  lugar de cada uma.
- **Apontar a câmera.** Toque ao vivo ou tire uma foto antes, num ponto ou num objeto. O objeto é
  reconhecido, recortado e vira uma paleta, guardada no cômodo ou na sessão que você escolher.

![Página da câmera, com uma xícara reconhecida](docs/camera.png)

## Resultados

O catálogo de exemplo é simulado, com 2.400 cores. Variações e erros foram plantados, então há uma
resposta certa para conferir.

| Pergunta | Resultado |
|---|---|
| Quantas cores têm uma irmã a menos de 2? | 75% |
| Quantas sobram de verdade? | 47% |
| Quanto estoque simulado está nas que sobram? | 42%, para 8% das vendas |
| Erros de nome encontrados | 21 de 24, sem alarme falso |

As duas primeiras linhas são fáceis de confundir. Num par de irmãs, as duas têm irmã, mas só uma
sobra. Usar a primeira como economia quase dobra a promessa.

A paleta da câmera foi avaliada em 400 cenas simuladas, com sombra e ruído:

| Método | Erro típico (ΔE) | Acerta quantas cores há |
|---|---|---|
| Média dos pixels | 18,2 | 23% |
| k-means com 4 grupos | 3,7 | 28% |
| k-means e junção por ΔE | 4,9 | 72% |
| O mesmo, com a sombra pesando menos | 5,3 | 96% |

O método escolhido não tem o menor erro de cor: troca um pouco dele por acertar quantas cores o
objeto tem. Sob lâmpada quente, o erro é de 9,7 e cai para 5,1 depois de apontar a câmera para uma
folha branca.

## Como funciona

| Etapa | O que faz |
|---|---|
| Cadastro | Separa RGB zerado e cores cujo nome não combina com o que está cadastrado |
| CIELAB | Converte o sRGB para o espaço da ISO/CIE 11664-4 |
| CIEDE2000 | Calcula a diferença. Confere com os 34 pares de teste de [Sharma, Wu e Dalal](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/) |
| Representantes | Percorre as cores da mais vendida para a menos vendida. Toda cor retirada fica abaixo do limite em relação à substituta |
| Visão | O MediaPipe acha os objetos e recorta o que foi tocado, no próprio aparelho |
| Paleta | Agrupa os pixels com k-means e junta os grupos que o olho leria como a mesma cor |

## Limites

- A norma define a conta, não o limite. O 2 usado no catálogo é uma convenção e deve ser ajustado a
  cada processo.
- RGB de cadastro e câmera de celular são aproximações. Para decidir sobre um material, a cor precisa
  ser lida com um espectrofotômetro, na luz em que será vista.
- Pela câmera, duas cores só são chamadas de parecidas abaixo de 5, porque esse é o erro típico do
  método.
- A avaliação da paleta usa cenas simuladas, não fotos medidas com instrumento.

## Privacidade

As imagens da câmera não saem do aparelho, e as cores guardadas ficam só no navegador. O site baixa
de fora as fontes, o Python e os modelos de visão.

## Usar com o seu catálogo

Um CSV com as colunas `codigo`, `nome` e `hex`. As colunas `vendas` e `estoque` são opcionais. O CSV
baixado na página da câmera também serve.

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"     # no Windows: .venv\Scripts\pip
python -m matiz analisar dados/catalogo.csv --saida substituicoes.csv
python -m matiz conferir "#3366aa" dados/catalogo.csv
python scripts/avaliar_paleta.py      # refaz a avaliação da câmera
python scripts/servir.py              # abre o site em http://localhost:8000
pytest
```

## Estrutura

```
matiz/
  cie.py, deltae.py       conversão de cor e diferença
  catalogo.py             leitura de CSV e catálogo simulado
  cadastro.py             erros de cadastro
  redundancia.py          irmãs, representantes e curvas
  triagem.py              cor nova contra o catálogo
  paleta.py, nomes.py     cores de um objeto e o nome delas
  ambiente.py             base por cômodo
  olho.py                 teste do olho
  relatorio.py            junta tudo para o terminal e o site
web/                      as duas páginas, em Python no navegador (Pyodide)
  visao.js                câmera, reconhecimento e recorte (MediaPipe)
scripts/                  gerar o catálogo, avaliar a paleta, montar e servir o site
```

A foto da xícara é de Rachel Michetti, em domínio público (CC0).
