"""Confere uma cor nova contra o catálogo antes de cadastrar."""

from dataclasses import dataclass

import numpy as np

from .catalogo import Cor
from .cie import rgb_para_lab
from .deltae import delta_e_2000

USAR, AVALIAR, CADASTRAR = "usar a existente", "avaliar", "cadastrar"


@dataclass(frozen=True)
class Parecer:
    decisao: str
    vizinhas: list[tuple[Cor, float]]


def conferir(
    rgb, cores: list[Cor], lab: np.ndarray, igual: float = 1, parecida: float = 2, quantas: int = 5
) -> Parecer:
    """Até `igual`, usa a existente; até `parecida`, alguém avalia; acima, a cor é nova.

    Os dois limites são ponto de partida. Cada processo deve ajustar os seus.
    """
    if not cores:
        return Parecer(CADASTRAR, [])
    d = delta_e_2000(rgb_para_lab(rgb), lab)
    perto = np.argsort(d, kind="stable")[:quantas]
    menor = d[perto[0]]
    decisao = USAR if menor <= igual else AVALIAR if menor <= parecida else CADASTRAR
    return Parecer(decisao, [(cores[i], float(d[i])) for i in perto])
