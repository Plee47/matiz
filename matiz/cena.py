"""Os grupos de coisas de um ambiente, para ler uma cena inteira de uma vez.

O modelo de cena dá a cada pixel um destes grupos. Eles vêm das 133 categorias do COCO, juntadas
até sobrar o que interessa a quem guarda cores: a parede, o piso, o prédio, o céu.
"""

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
