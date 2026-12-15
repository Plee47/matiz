import numpy as np
import pytest

from matiz.cie import hex_para_rgb, lab_para_rgb, rgb_para_hex, rgb_para_lab


def test_branco_preto_e_cinza_nao_tem_matiz():
    lab = rgb_para_lab([[255, 255, 255], [0, 0, 0], [119, 119, 119]])
    assert np.allclose(lab[0], [100, 0, 0], atol=1e-9)
    assert np.allclose(lab[1], [0, 0, 0], atol=1e-9)
    assert np.allclose(lab[2], [50.03, 0, 0], atol=0.01)


def test_vermelho_puro_tem_o_valor_conhecido():
    assert np.allclose(rgb_para_lab([255, 0, 0]), [53.24, 80.09, 67.20], atol=0.01)


def test_ida_e_volta_devolve_o_mesmo_rgb():
    rgb = np.random.default_rng(1).integers(0, 256, (5000, 3))
    volta, cabe = lab_para_rgb(rgb_para_lab(rgb))
    assert np.array_equal(volta, rgb)
    assert cabe.all()


def test_cor_que_a_tela_nao_mostra_e_avisada():
    _, cabe = lab_para_rgb([50, -120, 0])
    assert not cabe


def test_hex():
    assert hex_para_rgb("#1a2B3c").tolist() == [26, 43, 60]
    assert rgb_para_hex([26, 43, 60]) == "#1a2b3c"
    with pytest.raises(ValueError, match="cor inválida"):
        hex_para_rgb("#12345")
