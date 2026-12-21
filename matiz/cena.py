"""Os grupos de coisas de um ambiente, para ler uma cena inteira de uma vez.

O modelo de cena dá a cada pixel um destes grupos. Eles vêm das 133 categorias do COCO, juntadas
até sobrar o que interessa a quem guarda cores: a parede, o piso, o prédio, o céu.
"""

from dataclasses import dataclass, field

import numpy as np

from .paleta import Tom, extrair

GRUPOS = (
    "Outro",
    "Parede",
    "Piso",
    "Teto",
    "Céu",
    "Prédio",
    "Árvore",
    "Grama",
    "Rua",
    "Terra",
    "Pedra",
    "Neve",
    "Água",
    "Cortina",
    "Janela",
    "Porta",
    "Tapete",
    "Mesa",
    "Armário",
    "Tecido",
    "Assento",
    "Cama",
    "Pessoa",
    "Veículo",
    "Planta",
    "Comida",
    "Cerca",
)
SEM_ROTULO = 255  # pixel que ninguém marcou: não conta no treino nem na medição

_COCO = {
    "Parede": "wall-brick wall-stone wall-tile wall-wood wall-other-merged",
    "Piso": "floor-wood floor-other-merged",
    "Teto": "ceiling-merged",
    "Céu": "sky-other-merged",
    "Prédio": "building-other-merged house roof bridge",
    "Árvore": "tree-merged",
    "Grama": "grass-merged playingfield",
    "Rua": "road pavement-merged railroad platform",
    "Terra": "dirt-merged sand gravel",
    "Pedra": "rock-merged mountain-merged",
    "Neve": "snow",
    "Água": "river sea water-other",
    "Cortina": "curtain window-blind",
    "Janela": "window-other",
    "Porta": "door-stuff",
    "Tapete": "rug-merged",
    "Mesa": "table-merged counter dining_table",
    "Armário": "cabinet-merged shelf",
    "Tecido": "blanket pillow towel",
    "Assento": "chair couch bench",
    "Cama": "bed",
    "Pessoa": "person",
    "Veículo": "bicycle car motorcycle airplane bus train truck boat",
    "Planta": "potted_plant flower",
    "Comida": (
        "food-other-merged fruit banana apple sandwich orange broccoli carrot hot_dog pizza "
        "donut cake"
    ),
    "Cerca": "fence-merged",
}
DE_COCO = {
    nome.replace("_", " "): GRUPOS.index(grupo)
    for grupo, nomes in _COCO.items()
    for nome in nomes.split()
}


def grupo_de(categoria: str) -> int:
    """O grupo de uma categoria do COCO. O que não tem grupo próprio cai em Outro."""
    return DE_COCO.get(categoria, 0)


# Coisas que se contam uma a uma. Quando o reconhecimento de objetos já achou uma delas, vale o
# nome dele (Sofá), que diz mais do que o do grupo (Assento).
AVULSOS = frozenset(
    GRUPOS.index(g) for g in ("Mesa", "Assento", "Cama", "Veículo", "Planta", "Comida")
)
# O nome que o reconhecimento de objetos dá e o grupo em que o modelo de cena põe a mesma coisa.
_NOMES = {
    "Mesa": "Mesa",
    "Assento": "Cadeira Sofá Banco",
    "Cama": "Cama",
    "Planta": "Planta",
    "Veículo": "Carro Moto Bicicleta",
    "Comida": "Banana Maçã Sanduíche Laranja Brócolis Cenoura Pizza Rosquinha Bolo",
}
PELO_NOME = {nome: GRUPOS.index(g) for g, nomes in _NOMES.items() for nome in nomes.split()}
FORA = frozenset((0, GRUPOS.index("Pessoa")))  # não se guarda a cor de "outro" nem de gente
CERTEZA = 0.5  # abaixo disto a rede está chutando, e o pixel fica sem nome
MINIMO = 0.02  # parte da foto que uma coisa precisa ocupar para entrar na lista


@dataclass(frozen=True)
class Regiao:
    nome: str
    parte: float  # da foto inteira
    caixa: tuple[int, int, int, int]  # x, y, largura e altura
    tons: list[Tom]
    onde: np.ndarray = field(repr=False, compare=False)  # os pixels dela na foto


def _caixa(onde: np.ndarray) -> tuple[int, int, int, int]:
    linhas, colunas = np.flatnonzero(onde.any(axis=1)), np.flatnonzero(onde.any(axis=0))
    x, y = int(colunas[0]), int(linhas[0])
    return x, y, int(colunas[-1]) - x + 1, int(linhas[-1]) - y + 1


def ampliar(mapa: np.ndarray, altura: int, largura: int) -> np.ndarray:
    """Estica um mapa até o tamanho da foto, repetindo o valor mais próximo."""
    linhas = np.arange(altura) * mapa.shape[0] // altura
    colunas = np.arange(largura) * mapa.shape[1] // largura
    return mapa[linhas[:, None], colunas]


def ler(
    imagem: np.ndarray,
    grupos: np.ndarray,
    certeza: np.ndarray,
    objetos: list[tuple] = (),
    minimo: float = MINIMO,
) -> list[Regiao]:
    """Tudo o que a foto tem, com as cores de cada coisa, da maior para a menor.

    `grupos` e `certeza` vêm do modelo de cena, um valor por pixel. `objetos` são as coisas que o
    reconhecimento de objetos achou: o nome, o recorte feito pelo toque e, se houver, a marca em
    volta (x, y, largura, altura). Elas entram na lista com o nome delas, e os pixels delas saem das
    superfícies, para o quadro não sujar a cor da parede.

    Quando o modelo de cena conhece aquele tipo de coisa, o contorno é o dele, dentro da marca: o
    toque no meio de uma mesa acerta a xícara que está em cima.
    """
    seguro = certeza >= CERTEZA
    livre = seguro
    achadas = []
    for nome, recorte, *marca in objetos:
        if marca and nome in PELO_NOME:
            x, y, w, h = (int(round(v)) for v in marca[0])
            meu = np.zeros(grupos.shape, bool)
            meu[max(0, y) : y + h, max(0, x) : x + w] = True
            meu &= seguro & (grupos == PELO_NOME[nome])
            if meu.sum() >= 0.2 * w * h:
                recorte = meu
        if recorte.mean() >= minimo / 4:
            achadas.append((nome, recorte))
        livre = livre & ~recorte
    cobertos = np.zeros(grupos.shape, bool)
    for _, recorte in achadas:
        cobertos |= recorte
    for g in np.unique(grupos[livre]):
        onde = livre & (grupos == g)
        if g in FORA or onde.mean() < minimo:
            continue
        if g in AVULSOS and (cobertos & (grupos == g)).sum() > onde.sum():
            continue  # o reconhecimento de objetos já pegou a maior parte
        achadas.append((GRUPOS[g], onde))
    regioes = [
        Regiao(nome, round(float(onde.mean()), 3), _caixa(onde), extrair(imagem[onde]), onde)
        for nome, onde in achadas
    ]
    return sorted(regioes, key=lambda r: -r.parte)
