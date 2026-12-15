"""Confere a fórmula com os 34 pares publicados por Sharma, Wu e Dalal (2005).

Eles foram escolhidos para quebrar implementações: cinzas, matizes dos dois lados do zero e a
região dos azuis. Origem: https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/
"""

from pathlib import Path

import numpy as np
import pytest

from matiz.deltae import delta_e_76, delta_e_2000, matriz

PARES = np.loadtxt(Path(__file__).parent / "dados" / "ciede2000_sharma.txt")


def test_sao_34_pares():
    assert PARES.shape == (34, 7)


@pytest.mark.parametrize("par", PARES, ids=[str(i + 1) for i in range(len(PARES))])
def test_bate_com_o_valor_publicado_nas_quatro_casas(par):
    assert delta_e_2000(par[:3], par[3:6]) == pytest.approx(par[6], abs=5.1e-5)


def test_a_ordem_das_cores_nao_importa():
    ida = delta_e_2000(PARES[:, :3], PARES[:, 3:6])
    volta = delta_e_2000(PARES[:, 3:6], PARES[:, :3])
    assert np.allclose(ida, volta)


def test_76_e_a_distancia_em_linha_reta():
    assert delta_e_76([50, 0, 0], [50, 3, 4]) == pytest.approx(5)


def test_matriz_em_blocos_da_o_mesmo_que_de_uma_vez():
    lab = PARES[:, :3]
    inteira = delta_e_2000(lab[:, None], lab[None])
    assert np.allclose(matriz(lab, bloco=7), inteira, atol=1e-4)
    assert np.allclose(np.diag(inteira), 0)
