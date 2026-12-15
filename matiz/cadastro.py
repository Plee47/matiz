"""Confere o cadastro antes de medir: um RGB errado estraga qualquer análise de cor."""

from collections import defaultdict

import numpy as np

from .catalogo import FAMILIAS, Cor, lab_de

NEUTRAS = {"cinza", "branco", "preto"}
MATIZES = {n.lower(): f[0] for n, f in FAMILIAS.items() if n.lower() not in NEUTRAS}


def pendentes(cores: list[Cor]) -> list[int]:
    """RGB 0,0,0. É o valor de um campo vazio, e nenhum material reflete zero de luz."""
    return [i for i, c in enumerate(cores) if c.hex == "#000000"]


def mesmo_rgb(cores: list[Cor]) -> list[list[int]]:
    """Grupos de cores com exatamente o mesmo RGB, sem contar as pendentes."""
    grupos = defaultdict(list)
    for i, cor in enumerate(cores):
        if cor.hex != "#000000":
            grupos[cor.hex].append(i)
    return [g for g in grupos.values() if len(g) > 1]


def nome_nao_combina(cores: list[Cor], folga: float = 70, croma_minimo: float = 18) -> list[int]:
    """Cores cujo nome diz um matiz e o RGB mostra outro, a mais de `folga` graus.

    Só olha cores com matiz visível: num cinza, o ângulo do matiz é ruído.
    """
    if not cores:
        return []
    lab = lab_de(cores)
    croma = np.hypot(lab[:, 1], lab[:, 2])
    matiz = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    achadas = []
    for i, cor in enumerate(cores):
        palavras = cor.nome.lower().split()
        esperados = [MATIZES[p] for p in palavras if p in MATIZES]
        if croma[i] < croma_minimo or len(esperados) != 1:
            continue
        distancia = abs((matiz[i] - esperados[0] + 180) % 360 - 180)
        if distancia > folga:
            achadas.append(i)
    return achadas
