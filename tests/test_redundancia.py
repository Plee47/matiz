import numpy as np
import pytest

from matiz.catalogo import lab_de, simular
from matiz.deltae import matriz
from matiz.redundancia import acumulo, distancia_da_irma, em_cadeia, representantes, resumir


def numa_linha(*posicoes):
    p = np.array(posicoes, float)
    return np.abs(p[:, None] - p[None])


@pytest.fixture(scope="module")
def distancias():
    return matriz(lab_de([c for c in simular(500) if not c.erro]))


def test_num_par_as_duas_tem_irma_mas_so_uma_sobra():
    r = resumir(numa_linha(0, 1, 50), 2)
    assert (r.com_irma, r.sobram, r.distintas) == (2, 1, 2)


def test_cadeia_junta_cores_distantes_e_representante_nao():
    d = numa_linha(0, 1.5, 3, 4.5, 6)
    assert len(set(em_cadeia(d, 2))) == 1
    destino = representantes(d, 2)
    assert destino.tolist() == [0, 0, 2, 2, 4]


def test_a_prioridade_decide_quem_fica():
    assert representantes(numa_linha(0, 1), 2, ordem=[1, 0]).tolist() == [1, 1]


@pytest.mark.parametrize("limite", [0.5, 1, 2, 4])
def test_toda_retirada_tem_substituta_dentro_do_limite(distancias, limite):
    destino = representantes(distancias, limite)
    assert (distancias[np.arange(len(destino)), destino] < limite).all()
    ficam = np.unique(destino)
    entre_si = distancias[np.ix_(ficam, ficam)] + np.eye(len(ficam)) * 99
    assert entre_si.min() >= limite


def test_sobram_menos_do_que_tem_irma(distancias):
    r = resumir(distancias, 2)
    assert 0 < r.sobram < r.com_irma < r.total
    assert r.com_irma == (distancia_da_irma(distancias) < 2).sum()


def test_acumulo_termina_no_numero_de_distintas(distancias):
    curva = acumulo(distancias, 2)
    assert curva[0] == 1
    assert curva[-1] == resumir(distancias, 2).distintas
