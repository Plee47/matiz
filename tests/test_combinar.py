import numpy as np

from matiz.catalogo import lab_de, simular
from matiz.combinar import REGRAS, ponto_de_partida, sugerir
from matiz.nomes import croma_e_matiz
from matiz.paleta import Tom

CORES = simular(800)
LAB = lab_de(CORES)


def polar(cor):
    lab = lab_de([cor])[0]
    return float(lab[0]), *croma_e_matiz(lab)


def test_cada_regra_da_uma_cor_diferente():
    achadas = sugerir([Tom("#3366aa", 1)], CORES, LAB)
    assert [nome for nome, _ in achadas] == list(REGRAS)
    assert len({c.codigo for _, c in achadas}) == len(REGRAS)


def test_as_regras_fazem_o_que_dizem():
    achadas = dict(sugerir([Tom("#3366aa", 1)], CORES, LAB))
    luz, _, matiz = polar(achadas["mais clara"])
    luz_escura = polar(achadas["mais escura"])[0]
    assert luz > 50 > luz_escura
    oposta = polar(achadas["oposta"])[2]
    assert abs((oposta - matiz + 180) % 360 - 180) > 120
    assert polar(achadas["neutra"])[1] < 12


def test_a_cor_manda_mesmo_quando_ha_mais_branco():
    base = ponto_de_partida([Tom("#f4f4f2", 0.7), Tom("#3366aa", 0.3)])
    assert croma_e_matiz(base)[0] > 30


def test_ambiente_neutro_recebe_cores_de_varios_matizes():
    achadas = sugerir([Tom("#dddddd", 0.6), Tom("#444444", 0.4)], CORES, LAB)
    matizes = np.array([polar(c)[2] for _, c in achadas])
    assert len(achadas) == 5
    assert all(polar(c)[1] > 15 for _, c in achadas)
    assert np.ptp(matizes) > 180


def test_nao_oferece_mais_escura_que_o_quase_preto():
    assert "mais escura" not in dict(sugerir([Tom("#290903", 1)], CORES, LAB))
    assert "mais clara" not in dict(sugerir([Tom("#fff3c4", 1)], CORES, LAB))
