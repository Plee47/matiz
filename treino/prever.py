"""Guarda o mapa de grupos que cada modelo prevê para as fotos de teste.

"posicao" não é uma rede: é a comparação mais simples possível. Ela responde, para cada lugar da
foto, o grupo que mais apareceu ali nas fotos de treino (céu em cima, piso embaixo).

    python -m treino.prever C:/dados-coco/cena leve
"""

import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from matiz.cena import GRUPOS, SEM_ROTULO
from treino.comum import Fotos
from treino.treinar import criar, prever

GRADE = 32


def mais_comum(fotos: Fotos) -> np.ndarray:
    """Uma grade com o grupo mais frequente em cada posição das fotos de treino."""
    contagem = np.zeros((GRADE, GRADE, len(GRUPOS)), np.int64)
    linhas, colunas = np.indices((GRADE, GRADE))
    for codigo in fotos.divisao["treino"]:
        pequeno = np.asarray(
            Image.fromarray(fotos.grupos(codigo)).resize((GRADE, GRADE), Image.NEAREST)
        )
        vale = pequeno != SEM_ROTULO
        np.add.at(contagem, (linhas[vale], colunas[vale], pequeno[vale]), 1)
    return contagem.argmax(axis=2).astype(np.uint8)


def guardar(pasta: Path, nome: str) -> None:
    fotos = Fotos(pasta)
    saida = pasta / "previsto" / nome
    saida.mkdir(parents=True, exist_ok=True)
    if nome == "posicao":
        grade = Image.fromarray(mais_comum(fotos))
    else:
        onde = "cuda" if torch.cuda.is_available() else "cpu"
        guardado = torch.load(pasta / f"{nome}.pt", map_location=onde)
        rede = criar(guardado["tipo"], pronta=False).to(onde).eval()
        rede.load_state_dict(guardado["pesos"])
    for codigo in fotos.divisao["teste"]:
        foto = fotos.foto(codigo)
        if nome == "posicao":
            mapa = grade.resize(foto.shape[1::-1], Image.NEAREST)
        else:
            mapa = Image.fromarray(prever(rede, foto, onde))
        mapa.save(saida / f"{codigo}.png")


if __name__ == "__main__":
    guardar(Path(sys.argv[1]), sys.argv[2])
