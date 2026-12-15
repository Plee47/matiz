import numpy as np
import pytest

from matiz.olho import ALVOS, limiar, rodadas


def test_rodadas_cobrem_os_alvos():
    for semente in range(20):
        d = sorted(r[2] for r in rodadas(np.random.default_rng(semente)))
        assert d[:2] == [0, 0]
        assert np.allclose(d, sorted(ALVOS), atol=0.6)


def test_limiar_de_quem_responde_sem_errar():
    assert limiar([(d, d > 1.8) for d in (0.5, 1, 1.5, 2, 3, 4)]) == pytest.approx(1.75)


def test_limiar_tolera_um_deslize():
    r = [(0.5, True), (1, False), (1.5, False), (2, True), (3, True)]
    assert limiar(r) == pytest.approx(1.75)


def test_limiar_com_empate_fica_no_meio():
    r = [(0.5, False), (1, True), (1.5, False), (2, True)]
    assert limiar(r) == pytest.approx((0.75 + 1.75) / 2)


def test_sem_os_dois_lados_nao_ha_limiar():
    assert limiar([(0, False), (1, True), (2, True)]) is None
    assert limiar([(1, False), (2, False)]) is None
