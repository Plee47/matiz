import numpy as np

from matiz.cena import DE_COCO, GRUPOS, ampliar, grupo_de, ler

PAREDE, PISO, ASSENTO, PESSOA = (GRUPOS.index(g) for g in ("Parede", "Piso", "Assento", "Pessoa"))


def cena():
    """Parede clara em cima, piso escuro embaixo e um sofá vermelho no meio."""
    imagem = np.zeros((40, 60, 3), np.uint8)
    grupos = np.full((40, 60), PAREDE, np.uint8)
    imagem[:25] = (230, 225, 210)
    imagem[25:] = (90, 60, 40)
    grupos[25:] = PISO
    imagem[15:30, 20:45] = (180, 30, 40)
    grupos[15:30, 20:45] = ASSENTO
    return imagem, grupos, np.full((40, 60), 255, np.uint8) / 255


def test_grupos_do_coco():
    assert grupo_de("wall-brick") == grupo_de("wall-other-merged") == PAREDE
    assert grupo_de("couch") == ASSENTO
    assert grupo_de("kite") == 0
    assert set(DE_COCO.values()) == set(range(1, len(GRUPOS)))


def test_le_a_cena_da_maior_para_a_menor():
    regioes = ler(*cena())
    assert [r.nome for r in regioes] == ["Parede", "Piso", "Assento"]
    assert regioes[0].tons[0].hex == "#e6e1d2"
    assert regioes[2].caixa == (20, 15, 25, 15)
    assert abs(sum(r.parte for r in regioes) - 1) < 0.01


def test_objeto_reconhecido_fica_com_o_nome_dele():
    imagem, grupos, certeza = cena()
    sofa = np.zeros(grupos.shape, bool)
    sofa[15:30, 20:44] = True
    regioes = ler(imagem, grupos, certeza, [("Sofá", sofa)])
    assert [r.nome for r in regioes] == ["Parede", "Piso", "Sofá"]


def test_contorno_do_modelo_vale_mais_que_o_do_toque():
    """O toque no meio do sofá pegou só uma almofada; o modelo de cena conhece o sofá inteiro."""
    imagem, grupos, certeza = cena()
    almofada = np.zeros(grupos.shape, bool)
    almofada[20:24, 30:34] = True
    regioes = ler(imagem, grupos, certeza, [("Sofá", almofada, (18, 13, 29, 19))])
    sofa = next(r for r in regioes if r.nome == "Sofá")
    assert sofa.caixa == (20, 15, 25, 15)
    assert "Assento" not in [r.nome for r in regioes]


def test_objeto_nao_suja_a_superficie():
    imagem, grupos, certeza = cena()
    quadro = np.zeros(grupos.shape, bool)
    quadro[2:12, 5:20] = True
    imagem[quadro] = (20, 90, 200)
    parede = next(
        r for r in ler(imagem, grupos, certeza, [("Quadro", quadro)]) if r.nome == "Parede"
    )
    assert [t.hex for t in parede.tons] == ["#e6e1d2"]


def test_sem_certeza_e_gente_ficam_de_fora():
    imagem, grupos, certeza = cena()
    certeza[25:] = 0.3
    grupos[:10] = PESSOA
    assert [r.nome for r in ler(imagem, grupos, certeza)] == ["Parede", "Assento"]


def test_coisa_pequena_demais_nao_entra():
    imagem, grupos, certeza = cena()
    grupos[0:2, 0:3] = GRUPOS.index("Janela")
    assert "Janela" not in [r.nome for r in ler(imagem, grupos, certeza)]


def test_ampliar_repete_o_vizinho():
    mapa = np.array([[1, 2], [3, 4]], np.uint8)
    grande = ampliar(mapa, 4, 6)
    assert grande.shape == (4, 6)
    assert grande[0].tolist() == [1, 1, 1, 2, 2, 2]
    assert grande[:, 0].tolist() == [1, 1, 3, 3]
