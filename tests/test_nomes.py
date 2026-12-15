import pytest

from matiz.cie import hex_para_rgb
from matiz.nomes import nomear

CONHECIDAS = {
    "#ffffff": "branco",
    "#fffeea": "branco",
    "#000000": "preto",
    "#808080": "cinza",
    "#d3d3d3": "cinza claro",
    "#ff0000": "vermelho",
    "#ffa500": "laranja",
    "#ffff00": "amarelo claro",
    "#008000": "verde",
    "#006400": "verde escuro",
    "#90ee90": "verde claro",
    "#40e0d0": "turquesa claro",
    "#4169e1": "azul",
    "#000080": "azul escuro",
    "#add8e6": "azul claro",
    "#800080": "roxo escuro",
    "#ff69b4": "rosa",
    "#ffc0cb": "rosa claro",
    "#8b4513": "marrom",
    "#d2b48c": "bege",
    "#808000": "verde-oliva",
    "#722f37": "vinho",
}


@pytest.mark.parametrize("cor,nome", CONHECIDAS.items())
def test_cores_de_nome_conhecido(cor, nome):
    assert nomear(hex_para_rgb(cor)) == nome


def test_toda_cor_tem_nome():
    for r in range(0, 256, 17):
        for g in range(0, 256, 17):
            for b in range(0, 256, 17):
                assert nomear([r, g, b])
