import numpy as np

from matiz.cie import rgb_para_lab
from matiz.deltae import delta_e_2000
from matiz.paleta import Tom, _curva, _linear
from matiz.repintar import mesmo_material, onde_pintar, repintar, trocar_cor

VERMELHO, AZUL, BRANCO = np.array([176, 48, 40]), np.array([40, 90, 170]), np.array([240, 240, 240])


def na_luz(cor, sombra, brilho=0.0):
    return _curva(np.clip(_linear(np.asarray(cor) / 255) * sombra + brilho, 0, 1)) * 255


def diferenca(a, b):
    return delta_e_2000(rgb_para_lab(a), rgb_para_lab(b))


def test_mantem_a_sombra():
    for sombra in (0.2, 0.6, 1.0):
        pintado = trocar_cor([na_luz(VERMELHO, sombra)], VERMELHO, AZUL)[0]
        assert diferenca(pintado, na_luz(AZUL, sombra)) < 0.5


def test_mantem_o_brilho():
    pintado = trocar_cor([na_luz(VERMELHO, 0.8, 0.3)], VERMELHO, AZUL)[0]
    assert diferenca(pintado, na_luz(AZUL, 0.8, 0.3)) < 1


def test_material_cinza_e_preto_nao_estouram():
    for cor in ([128, 128, 128], [14, 14, 14], [0, 0, 0]):
        pintado = trocar_cor([cor], cor, AZUL)[0]
        assert np.isfinite(pintado).all()
        assert (pintado <= AZUL + 1).all()


def test_reflexo_num_objeto_preto_continua_claro():
    pintado = trocar_cor([[230, 230, 230]], [14, 14, 14], AZUL)[0]
    assert rgb_para_lab(pintado)[0] > 85


def test_sombra_funda_e_o_mesmo_material():
    sombra = "#{:02x}{:02x}{:02x}".format(*np.rint(na_luz(VERMELHO, 0.2)).astype(int))
    tons = [Tom("#b03028", 0.5), Tom(sombra, 0.2), Tom("#285aaa", 0.3)]
    assert mesmo_material(tons, 0) == [0, 1]


def test_so_pinta_o_tom_escolhido_dentro_do_objeto():
    imagem = np.zeros((30, 30, 3), np.uint8)
    imagem[:, :10], imagem[:, 10:20], imagem[:, 20:] = VERMELHO, BRANCO, VERMELHO
    dentro = np.zeros((30, 30), bool)
    dentro[:, :20] = True  # o vermelho da direita é de outro objeto
    tinta = onde_pintar(imagem, dentro, [Tom("#b03028", 0.5), Tom("#f0f0f0", 0.5)], 0)
    nova = repintar(imagem, tinta, VERMELHO, AZUL)
    assert diferenca(nova[15, 4], AZUL) < 1
    assert (nova[15, 15] == BRANCO).all()
    assert (nova[15, 28] == VERMELHO).all()


def test_sem_objeto_nao_pinta_nada():
    imagem = np.full((5, 5, 3), 90, np.uint8)
    tinta = onde_pintar(imagem, np.zeros((5, 5), bool), [Tom("#5a5a5a", 1)], 0)
    assert (repintar(imagem, tinta, [90, 90, 90], AZUL) == imagem).all()
