import numpy as np
import pytest

from matiz.catalogo import Cor, lab_de, variar
from matiz.cie import hex_para_rgb, rgb_para_lab
from matiz.triagem import AVALIAR, CADASTRAR, USAR, conferir

CORES = [Cor("1", "Azul", "#2060c0"), Cor("2", "Verde", "#308050"), Cor("3", "Rosa", "#e090b0")]
LAB = lab_de(CORES)


@pytest.mark.parametrize("alvo,decisao", [(0.6, USAR), (1.5, AVALIAR), (5, CADASTRAR)])
def test_decisao_pela_distancia(alvo, decisao):
    sorte = np.random.default_rng(3)
    nova = variar(rgb_para_lab(hex_para_rgb("#308050")), alvo, sorte)
    parecer = conferir(nova, CORES, LAB)
    assert parecer.decisao == decisao
    assert parecer.vizinhas[0][0].codigo == "2"


def test_vizinhas_da_mais_perto_para_a_mais_longe():
    d = [v for _, v in conferir([32, 96, 192], CORES, LAB).vizinhas]
    assert d[0] == 0
    assert d == sorted(d)


def test_catalogo_vazio_aceita_a_cor():
    assert conferir([1, 2, 3], [], np.empty((0, 3))).decisao == CADASTRAR
