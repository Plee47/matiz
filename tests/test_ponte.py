import json
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "web"))

from ponte import abrir, porcentos  # noqa: E402


@pytest.fixture()
def pedir():
    atender = abrir(str(RAIZ / "dados" / "catalogo.csv"))

    def pedido(acao, *valores):
        saida = atender(acao, *valores)
        return saida if isinstance(saida, bytes) else json.loads(saida)

    return pedido


def foto():
    """Um quadrado vermelho sobre fundo branco, em RGBA."""
    imagem = np.full((40, 60, 4), 255, np.uint8)
    imagem[10:30, 20:40, :3] = [176, 48, 40]
    dentro = np.zeros((40, 60), np.uint8)
    dentro[10:30, 20:40] = 1
    return imagem, dentro


def test_o_teste_do_olho_vai_ate_o_fim(pedir):
    estado = pedir("teste_comecar")
    while not estado["acabou"]:
        assert len(estado["cores"]) == 4
        estado = pedir("teste_responder", 0)
    assert estado["feitas"] == estado["total"]
    baixo, meio, alto = estado["faixa"]
    assert baixo <= meio <= alto


def test_captura_pinta_e_guarda(pedir):
    imagem, dentro = foto()
    medida = pedir("capturar", imagem.tobytes(), 60, 40, dentro.tobytes(), False)
    assert medida["tons"][0]["nome"] == "vermelho"
    sobre = pedir("sobre_o_tom", 0)
    assert len(sobre["sugestoes"]) == 6
    assert sobre["catalogo"]["delta"] < 5

    nova = np.frombuffer(pedir("pintar", 0, "#285aaa"), np.uint8).reshape(40, 60, 4)
    assert np.abs(nova[20, 30, :3].astype(int) - [40, 90, 170]).max() <= 2
    assert (nova[2, 2] == 255).all()
    original = np.frombuffer(pedir("pintar", 0, None), np.uint8).reshape(40, 60, 4)
    assert (original == imagem).all()

    casa = pedir("base_guardar", "Sala", "Almofada", "", "#285aaa", 0)
    item = casa["ambientes"][0]["itens"][0]
    assert (item["nome"], item["ideia"], item["ideia_nome"]) == ("Almofada", "#285aaa", "azul")
    assert pedir("base_abrir", casa["json"])["ambientes"] == casa["ambientes"]
    assert pedir("base_apagar", item["id"])["ambientes"] == []


def test_o_tom_escolhido_e_o_que_estava_debaixo_do_dedo(pedir):
    imagem, _ = foto()
    tudo = np.ones((40, 60), np.uint8)
    for x, y, nome in ((30, 20, "vermelho"), (5, 5, "branco")):
        medida = pedir("capturar", imagem.tobytes(), 60, 40, tudo.tobytes(), False, x, y)
        assert medida["tons"][medida["tom"]]["nome"] == nome


def test_a_folha_branca_corrige_a_foto(pedir):
    folha = np.tile(np.array([250, 235, 190], np.uint8), (50, 1))
    assert pedir("folha", folha.tobytes())["certo"]
    cor = pedir("ao_vivo", folha.tobytes())["hex"]
    r, g, b = (int(cor[i : i + 2], 16) for i in (1, 3, 5))
    assert max(r, g, b) - min(r, g, b) <= 1
    assert not pedir("folha", np.zeros((50, 3), np.uint8).tobytes())["certo"]


def test_abre_base_guardada_antes_da_ideia_existir(pedir):
    antiga = [
        {"id": 1, "ambiente": "Sala", "nome": "Sofá", "tons": [{"hex": "#3366aa", "parte": 1}]}
    ]
    casa = pedir("base_abrir", json.dumps(antiga))
    assert casa["ambientes"][0]["itens"][0]["ideia"] == ""


def test_nao_atende_o_que_nao_e_pedido(pedir):
    with pytest.raises(ValueError, match="desconhecido"):
        pedir("__init__", "x")


def test_porcentos_somam_cem():
    assert sum(porcentos({"a": 1 / 3, "b": 1 / 3, "c": 1 / 3}).values()) == 100


def cena():
    """Parede clara em cima, piso escuro embaixo, lidos por um modelo que viu a foto pela metade."""
    imagem = np.full((40, 60, 4), 255, np.uint8)
    imagem[:24, :, :3] = [230, 225, 210]
    imagem[24:, :, :3] = [90, 60, 40]
    imagem[10:20, 20:40, :3] = [176, 48, 40]
    grupo = np.full((20, 30), 1, np.uint8)
    grupo[12:] = 2
    quadro = np.zeros((40, 60), np.uint8)
    quadro[10:20, 20:40] = 1
    return imagem, grupo, np.full((20, 30), 230, np.uint8), quadro


def pedido_de_cena(objetos, recortes=b""):
    imagem, grupo, certeza, _ = cena()
    sobre = {"largura": 60, "altura": 40, "mapa": [30, 20], "objetos": objetos}
    return imagem.tobytes(), grupo.tobytes(), certeza.tobytes(), recortes, json.dumps(sobre)


def test_le_o_ambiente_e_guarda_tudo(pedir):
    quadro = cena()[3]
    objetos = [{"nome": "Quadro", "marca": [20, 10, 20, 10]}]
    lida = pedir("cena", *pedido_de_cena(objetos, quadro.tobytes()))
    assert [r["nome"] for r in lida["regioes"]] == ["Parede", "Piso", "Quadro"]
    assert lida["regioes"][0]["tons"][0]["hex"] == "#e6e1d2"
    mapa = np.frombuffer(pedir("cena_mapa"), np.uint8).reshape(40, 60)
    assert mapa[0, 0] == 0 and mapa[39, 0] == 1 and mapa[15, 30] == 2
    itens = [
        {"qual": 0, "nome": "", "imagem": ""},
        {"qual": 2, "nome": "Quadro da sala", "imagem": ""},
    ]
    casa = pedir("cena_guardar", "Sala", json.dumps(itens))
    assert casa["quantas"] == 2
    assert [i["nome"] for i in casa["ambientes"][0]["itens"]] == ["Parede", "Quadro da sala"]


def test_abre_uma_coisa_do_ambiente_para_pintar(pedir):
    pedir("cena", *pedido_de_cena([]))
    medida = pedir("cena_abrir", 1)
    assert medida["tons"][0]["hex"] == "#5a3c28"
    pintada = np.frombuffer(pedir("pintar", 0, "#2f7d8f"), np.uint8).reshape(40, 60, 4)
    assert pintada[39, 0, :3].tolist() != [90, 60, 40]
    assert pintada[0, 0, :3].tolist() == [230, 225, 210]
