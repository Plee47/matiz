import numpy as np
import pytest

from matiz.cie import hex_para_rgb, rgb_para_lab
from matiz.deltae import delta_e_2000
from matiz.paleta import equilibrar, extrair, ganhos_do_branco


def distancia(hex_achado, rgb):
    return float(delta_e_2000(rgb_para_lab(hex_para_rgb(hex_achado)), rgb_para_lab(rgb)))


def test_objeto_de_uma_cor_com_sombra_tem_uma_cor():
    sorte = np.random.default_rng(0)
    pixels = np.array([60, 110, 180]) * sorte.uniform(0.8, 1, (3000, 1))
    tons = extrair(pixels)
    assert len(tons) == 1
    assert tons[0].parte == 1


def test_duas_cores_com_a_parte_de_cada_uma():
    pixels = np.vstack([np.tile([200, 60, 50], (700, 1)), np.tile([240, 235, 225], (300, 1))])
    vermelho, claro = extrair(pixels)
    assert distancia(vermelho.hex, [200, 60, 50]) < 1
    assert distancia(claro.hex, [240, 235, 225]) < 1
    assert vermelho.parte == pytest.approx(0.7, abs=0.04)


def test_respingo_pequeno_nao_vira_cor():
    pixels = np.vstack([np.tile([90, 120, 90], (980, 1)), np.tile([255, 0, 0], (20, 1))])
    assert len(extrair(pixels)) == 1


def test_sem_pixels_e_um_pixel_so():
    assert extrair(np.empty((0, 3))) == []
    assert [t.hex for t in extrair([[18, 52, 86]])] == ["#123456"]


def test_folha_branca_tira_o_tom_da_luz():
    amarelada = np.tile([250, 225, 180], (50, 1))
    ganhos = ganhos_do_branco(amarelada)
    corrigida = equilibrar(amarelada, ganhos)[0]
    assert np.ptp(corrigida) < 1


@pytest.mark.parametrize("cor,motivo", [([10, 10, 10], "escuro"), ([250, 60, 40], "colorido")])
def test_branco_invalido_e_recusado(cor, motivo):
    with pytest.raises(ValueError, match=motivo):
        ganhos_do_branco([cor])
