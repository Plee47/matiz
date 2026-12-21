# Matiz

Quantas cores de um catálogo são, na prática, a mesma? Depende de quem olha. O Matiz mede o que o seu
olho distingue, aplica isso a um catálogo de 2.400 cores e, pela câmera do celular, lê as cores de
tudo o que há num ambiente e mostra como cada coisa ficaria em outra cor.

**[Abrir o site](https://plee47.github.io/matiz/)** · [Câmera](https://plee47.github.io/matiz/camera.html)

![O catálogo em três dimensões, com 1.189 cores representando 2.259](docs/inicio.png)

## O que dá para fazer

- **Andar pelo espaço de cores.** Cada ponto é uma cor. Ao subir o limite, as repetidas voam para
  dentro da que fica no lugar delas.
- **Medir o seu olho.** São 14 perguntas de "ache a diferente". Cada resposta escolhe a próxima, e o
  resultado passa a valer no catálogo.
- **Experimentar outra cor.** Toque num objeto pela câmera. Ele é recortado, medido e repintado, com a
  sombra e o brilho no lugar.
- **Ler o ambiente inteiro.** Uma foto vira uma lista: parede, piso, cortina, cadeira, céu, prédio.
  Cada coisa vem recortada, com nome e com as suas cores, e vai para a base de uma vez.
- **Guardar por cômodo.** Cada ambiente ganha um retrato das cores, as ideias de troca e uma cartela
  para baixar.

![Uma xícara vermelha repintada de azul na página da câmera](docs/camera.png)

![O modo Ambiente separa a xícara da mesa e lista as cores de cada uma](docs/ambiente.png)

## Resultados

Cada método foi comparado com um mais simples e com resposta conhecida. O modelo de cena foi medido
em fotos reais; os outros, em simulações.

**O modelo de cena**, em 500 fotos reais marcadas à mão, pixel a pixel, que ficaram fora do treino. A
câmera de antes só dava nome a objetos soltos. Parede, piso, céu e prédio ficavam sem nome:

| Quem dá o nome | Área da foto com o nome certo | Acerto médio por grupo (IoU) | Tamanho |
|---|---|---|---|
| O grupo mais comum em cada posição | 11% | 0,02 | |
| A câmera de antes, com modelos prontos | 18% | | 11 MB |
| Rede leve, só o fim treinado | 63% | 0,49 | 13 MB |
| **Rede leve, treinada inteira** | **65%** | **0,52** | 13 MB |
| Rede maior, treinada inteira | 65% | 0,50 | 44 MB |

Numa parede, num piso ou num prédio, o recorte do modelo coincide em 63% com o marcado à mão. O recorte
por toque, que era o único jeito, coincide em 19%. Com isso o erro de cor cai de 4,9 para 2,3, perto
do que duas leituras da mesma coisa já diferem (1,9).

Três coisas que a medição mostrou:

- A rede maior não ganhou. Com 4.000 fotos de treino, três vezes mais peso para baixar não comprou
  acerto. Ficou a leve.
- A versão de 8 bits tem 3,7 MB em vez de 12,9, mas o acerto cai de 0,50 para 0,45 e ela é só 15%
  mais rápida. Ficou a inteira.
- O acerto muda muito de um grupo para outro. Céu (0,89), água (0,82) e neve (0,77) saem bem. Porta
  (0,14), planta (0,24), tecido (0,25) e pedra (0,32) saem mal.

**O teste do olho**, com 2.000 pessoas simuladas. Escolher as perguntas vale mais do que fazer muitas:

| Perguntas | Escolhidas pela resposta anterior | Fixas |
|---|---|---|
| 5 | 27% de erro | 36% |
| 14 | **15%** | 23% |
| 24 | 11% | 17% |

A faixa que o teste mostra foi feita para conter o valor certo em 80% das vezes, e contém em 84%.

**A pintura**, em 400 objetos simulados, contra a foto do objeto pintado de verdade. Duas fotos iguais
já diferem 2,9, só pelo ruído:

| Método | Objeto claro (ΔE) | Objeto escuro (ΔE) |
|---|---|---|
| Cor chapada | 5,2 | 5,3 |
| Proporção no RGB | 4,0 | 7,6 |
| Soma no CIELAB | 4,0 | 5,2 |
| **Cor e brilho separados** | **2,5** | **3,2** |

**As cores de um objeto**, em 400 cenas com sombra e ruído:

| Método | Erro típico (ΔE) | Acerta quantas cores há |
|---|---|---|
| Média dos pixels | 18,2 | 23% |
| k-means com 4 grupos | 3,7 | 28% |
| k-means e junção por ΔE | 4,9 | 72% |
| **O mesmo, com a sombra pesando menos** | 5,3 | **96%** |

Este não tem o menor erro de cor: troca um pouco dele por acertar a quantidade. Sob lâmpada quente, o
erro é de 9,7 e cai para 5,1 depois de apontar a câmera para uma folha branca.

**O catálogo**, simulado, com repetições e erros plantados:

| Pergunta, com limite 2 | Resultado |
|---|---|
| Quantas cores têm uma irmã? | 75% |
| Quantas sobram de verdade? | 47% |
| Quanto estoque está nas que sobram? | 42%, para 8% das vendas |
| Erros de nome encontrados | 21 de 24, sem alarme falso |

Num par de irmãs, as duas têm irmã, mas só uma sobra. Usar a primeira linha como economia promete
bem mais do que dá para entregar.

## Como funciona

| Parte | Método |
|---|---|
| Diferença de cor | CIELAB (ISO/CIE 11664-4) e CIEDE2000 (ISO/CIE 11664-6). Confere com os 34 pares de [Sharma, Wu e Dalal](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/) |
| Teste do olho | Escolha forçada entre quatro quadros e estimativa bayesiana, com a próxima pergunta escolhida pelo ganho de informação |
| Redundância | Percorre as cores da mais vendida para a menos vendida. Toda cor retirada fica abaixo do limite em relação à substituta |
| Recorte | O MediaPipe acha os objetos e o contorno do que foi tocado |
| Ambiente | Uma rede de segmentação (LR-ASPP sobre MobileNetV3) treinada aqui dá a cada pixel um de 27 grupos. Onde ela não tem certeza, não dá nome. Roda no navegador pelo ONNX Runtime |
| Cores do objeto | k-means com grupos de sobra, juntados quando o olho leria a mesma cor |
| Pintura | Modelo dicromático de reflexão: separa a cor do material do brilho da luz, pixel a pixel |
| Sugestões | Relações do círculo de cores, sempre com uma cor que existe no catálogo |

Toda conta de cor é feita em Python, que roda no navegador (Pyodide) num processo separado da tela. O
JavaScript desenha, abre a câmera e faz os pedidos.

## Limites

- A norma define a conta, não o limite. O 2 é uma convenção e deve ser ajustado a cada processo.
- O resultado do teste vale para uma pessoa, numa tela, numa luz. Não é exame de vista.
- Câmera de celular não é instrumento. Para decidir sobre um material, a cor precisa ser lida com um
  espectrofotômetro, na luz em que será vista.
- As avaliações usam simulações, não fotos medidas com instrumento. A exceção é o modelo de cena, e
  nele a cor certa é a da própria foto, dentro do recorte feito à mão.
- O modelo de cena conhece 27 grupos. O que não cabe em nenhum fica sem nome, e aí resta o toque. Um
  terço da área de uma foto ainda sai sem nome ou com o nome errado.
- O modelo foi treinado com 4.000 fotos do COCO, que são fotos do dia a dia, a maioria de fora do
  Brasil. Em cenas diferentes dessas, o acerto deve ser menor.
- A pintura troca um tom por vez. Se outra parte do objeto tiver a mesma cor, ela muda junto.
- O recorte automático pode deixar um pedaço de fora. O botão "Incluir outra parte" resolve.

## Privacidade

As imagens não saem do aparelho, e as cores guardadas ficam só no navegador. O site baixa de fora as
fontes, o Python e os modelos de visão: uns 20 MB na primeira visita. Depois, abre sem internet. O
modo Ambiente baixa mais uns 25 MB, só quando é usado. Para ele funcionar sem internet, precisa ter
sido usado uma vez depois da primeira visita.

## Usar com o seu catálogo

Um CSV com as colunas `codigo`, `nome` e `hex`. As colunas `vendas` e `estoque` são opcionais. O CSV
baixado na câmera também serve.

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"     # no Windows: .venv\Scripts\pip
python -m matiz analisar dados/catalogo.csv --saida substituicoes.csv
python -m matiz conferir "#3366aa" dados/catalogo.csv
python scripts/servir.py              # abre o site em http://localhost:8000
pytest
```

As avaliações são refeitas com `avaliar_teste.py`, `avaliar_pintura.py` e `avaliar_paleta.py`, na pasta
`scripts`. Os números da página saem delas na hora de montar o site.

### Treinar o modelo de cena

Precisa das fotos de validação do [COCO](https://cocodataset.org) de 2017 (`val2017`) e das marcações
panópticas, numa pasta fora do repositório, e de uma placa de vídeo.

```bash
pip install -e ".[treino,camera]"
python -m treino.preparar pasta-do-coco pasta-do-coco/cena        # junta as 133 categorias em 27 grupos
python -m treino.medir_camera pasta-do-coco/cena pasta-dos-modelos # o que a câmera de antes reconhece
python -m treino.treinar pasta-do-coco/cena pasta-do-coco/cena/leve.pt --epocas 40
python -m treino.prever pasta-do-coco/cena leve                    # as 500 fotos de teste
python scripts/avaliar_cena.py pasta-do-coco/cena
python -m treino.exportar pasta-do-coco/cena/leve.pt web/cena.onnx
python -m treino.compactar pasta-do-coco/cena web/cena.onnx        # compara com a versão de 8 bits
```

As 5.000 fotos são divididas em 4.000 para treinar, 500 para escolher a melhor rodada e 500 para o
teste, sempre do mesmo jeito.

## Estrutura

```
matiz/
  cie.py, deltae.py       conversão de cor e diferença
  catalogo.py             leitura de CSV e catálogo simulado
  cadastro.py             erros de cadastro
  redundancia.py          irmãs, representantes e fusões
  triagem.py              cor nova contra o catálogo
  limiar.py               teste do olho
  paleta.py, nomes.py     cores de um objeto e o nome delas
  repintar.py             troca a cor, mantém sombra e brilho
  combinar.py             sugestões do catálogo
  cena.py                 os 27 grupos e a leitura de um ambiente inteiro
  ambiente.py             base por cômodo
  relatorio.py            junta tudo para o terminal e o site
treino/                   prepara as fotos, treina, mede e exporta o modelo de cena
web/
  ponte.py                o que as páginas podem pedir ao Python
  js/                     espaço 3D, teste, câmera, visão, cena e casa
  cena.onnx               o modelo de cena treinado
  sw.js                   guarda o site no aparelho
scripts/                  gerar o catálogo, avaliar os métodos, montar e servir o site
```

A foto da xícara é de Rachel Michetti, em domínio público (CC0).

O modelo de cena foi treinado com fotos e marcações do [COCO](https://cocodataset.org) (Lin et al.,
2014; Kirillov et al., 2019), a partir de uma rede do torchvision. As marcações têm licença CC BY 4.0.
As fotos são de quem as tirou, cada uma com a sua licença, e por isso nenhuma está neste repositório.
O modelo serve para estudo.
