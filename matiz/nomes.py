"""Dá um nome comum a uma cor, a partir da luminosidade, do croma e do matiz."""

import numpy as np

from .cie import rgb_para_lab

# Até que ângulo de matiz vai cada família. O que passa do último volta ao começo: é rosa.
FAMILIAS = [
    (20, "rosa"),
    (50, "vermelho"),
    (80, "laranja"),
    (110, "amarelo"),
    (165, "verde"),
    (215, "turquesa"),
    (308, "azul"),
    (340, "roxo"),
    (360, "rosa"),
]


def croma_e_matiz(lab) -> tuple[float, float]:
    return float(np.hypot(lab[1], lab[2])), float(np.degrees(np.arctan2(lab[2], lab[1])) % 360)


def nomear(rgb) -> str:
    lab = rgb_para_lab(rgb)
    luz = float(lab[0])
    croma, matiz = croma_e_matiz(lab)
    terroso = 45 <= matiz < 110
    if luz < 12 or (luz < 20 and croma < 10):
        return "preto"
    if luz > 93 and croma < 11:
        return "branco"
    if croma < 7 or (terroso and croma < 13 and luz < 70):
        return "cinza" + _tom(luz)
    if terroso and luz >= 68 and croma < 32:
        return "bege"
    if 45 <= matiz < 85 and luz < 55:
        return "marrom" + (" escuro" if luz < 28 else "")
    if 85 <= matiz < 115 and luz < 60:
        return "verde-oliva"
    familia = next(nome for ate, nome in FAMILIAS if matiz < ate or ate == 360)
    if familia == "rosa" and luz < 45:
        familia = "vinho" if matiz < 90 else "roxo"
    if familia == "vermelho" and luz > 68:
        familia = "rosa"
    if familia == "vinho":
        return familia
    return familia + _tom(luz)


def _tom(luz: float) -> str:
    return " claro" if luz > 75 else " escuro" if luz < 38 else ""
