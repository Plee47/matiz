"""Um teste rápido: a partir de que Delta E a pessoa enxerga a diferença nesta tela?

Não é um exame. A tela não é calibrada e são poucas rodadas, mas basta para mostrar que o limite
muda de pessoa para pessoa e que nenhum número serve para todo mundo.
"""

import numpy as np

from .catalogo import variar
from .cie import lab_para_rgb, rgb_para_lab
from .deltae import delta_e_2000

ALVOS = (0, 0, 0.6, 1, 1, 1.5, 1.5, 2, 2.5, 3, 4, 6)


def rodadas(sorte: np.random.Generator) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """Pares de RGB e a diferença real entre eles, já com o arredondamento da tela."""
    pares = []
    for alvo in sorte.permutation(ALVOS):
        cabe = False
        while not cabe:
            h, c = sorte.uniform(0, 2 * np.pi), sorte.uniform(8, 42)
            rgb, cabe = lab_para_rgb([sorte.uniform(38, 78), c * np.cos(h), c * np.sin(h)])
        lab = rgb_para_lab(rgb)
        outra = variar(lab, alvo, sorte) if alvo else rgb
        pares.append((rgb, outra, float(delta_e_2000(lab, rgb_para_lab(outra)))))
    return pares


def limiar(respostas: list[tuple[float, bool]]) -> float | None:
    """O corte que melhor separa "vi diferença" de "não vi". None se faltar um dos lados.

    Pares idênticos ficam de fora: servem para pegar quem responde "diferentes" por reflexo.
    """
    uteis = sorted((d, viu) for d, viu in respostas if d > 0)
    if len({viu for _, viu in uteis}) < 2:
        return None
    cortes = [(a[0] + b[0]) / 2 for a, b in zip(uteis, uteis[1:], strict=False)]
    erros = [sum(viu != (d > corte) for d, viu in uteis) for corte in cortes]
    melhores = [c for c, e in zip(cortes, erros, strict=True) if e == min(erros)]
    return float(np.mean(melhores))
