"""O que o treino e a medição têm em comum: abrir as fotos preparadas e escolher onde tocar."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

from matiz.cena import GRUPOS

# Grupos que são superfície ou fundo: não se contam um a um, como os objetos.
OBJETOS = {"Outro", "Assento", "Cama", "Pessoa", "Veículo", "Planta", "Comida"}
SUPERFICIES = [i for i, g in enumerate(GRUPOS) if g not in OBJETOS]


class Fotos:
    """As fotos preparadas por treino.preparar, com os mapas de grupo e de parte."""

    def __init__(self, pasta: str | Path) -> None:
        self.pasta = Path(pasta)
        self.divisao = json.loads((self.pasta / "divisao.json").read_text(encoding="utf-8"))
        self.descricao = json.loads((self.pasta / "partes.json").read_text(encoding="utf-8"))

    def foto(self, codigo: int) -> np.ndarray:
        return np.asarray(Image.open(self.pasta / "fotos" / f"{codigo}.jpg").convert("RGB"))

    def grupos(self, codigo: int) -> np.ndarray:
        return np.asarray(Image.open(self.pasta / "grupos" / f"{codigo}.png"))

    def partes(self, codigo: int) -> np.ndarray:
        return np.asarray(Image.open(self.pasta / "partes" / f"{codigo}.png"))

    def de(self, codigo: int) -> list[dict]:
        return self.descricao[str(codigo)]


def ponto_dentro(mascara: np.ndarray) -> tuple[int, int]:
    """O ponto mais afastado da borda: onde uma pessoa tocaria para escolher aquela coisa."""
    atual = mascara
    while True:
        menor = atual.copy()
        menor[1:] &= atual[:-1]
        menor[:-1] &= atual[1:]
        menor[:, 1:] &= atual[:, :-1]
        menor[:, :-1] &= atual[:, 1:]
        if not menor.any():
            break
        atual = menor
    ys, xs = np.nonzero(atual)
    meio = np.argmin((ys - ys.mean()) ** 2 + (xs - xs.mean()) ** 2)
    return int(xs[meio]), int(ys[meio])


def para_medir(fotos: Fotos, codigo: int, objeto: float = 0.01, superficie: float = 0.03):
    """O que há numa foto, grande o bastante para alguém querer guardar a cor.

    Devolve (chave, categoria, máscara). Um objeto é uma coisa só, como uma xícara. Uma superfície é
    tudo o que a foto tem de um grupo, como a parede inteira. Pessoas ficam de fora, e também os
    amontoados que o COCO marca como uma coisa só.
    """
    partes = fotos.partes(codigo)
    for d in fotos.de(codigo):
        mascara = partes == d["parte"]
        if (
            d["objeto"]
            and d["categoria"] != "person"
            and not d["varios"]
            and mascara.mean() >= objeto
        ):
            yield f"objeto{d['parte']}", d["categoria"], mascara
    grupos = fotos.grupos(codigo)
    for g in SUPERFICIES:
        mascara = grupos == g
        if mascara.mean() >= superficie:
            yield f"grupo{g}", GRUPOS[g], mascara
