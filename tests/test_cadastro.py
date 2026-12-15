from matiz.cadastro import mesmo_rgb, nome_nao_combina, pendentes
from matiz.catalogo import Cor, simular


def cor(nome, hexa):
    return Cor("x", nome, hexa)


def test_pendente_e_o_rgb_zerado():
    assert pendentes([cor("Amarelo", "#000000"), cor("Preto", "#101012")]) == [0]


def test_mesmo_rgb_ignora_pendentes():
    cores = [cor("A", "#000000"), cor("B", "#000000"), cor("C", "#123456"), cor("D", "#123456")]
    assert mesmo_rgb(cores) == [[2, 3]]


def test_nome_que_nao_combina():
    cores = [
        cor("Azul Cais", "#c06020"),
        cor("Azul Cais", "#2060c0"),
        cor("Cinza Cais", "#c06020"),
        cor("Azul Cais", "#808285"),
        cor("Verde Azul", "#c06020"),
    ]
    assert nome_nao_combina(cores) == [0]
    assert nome_nao_combina([]) == []


def test_acha_os_erros_plantados_sem_alarme_falso():
    cores = simular()
    assert {i for i, c in enumerate(cores) if c.erro == "pendente"} == set(pendentes(cores))
    trocadas = {i for i, c in enumerate(cores) if c.erro == "trocado"}
    achadas = set(nome_nao_combina(cores)) - set(pendentes(cores))
    assert len(achadas & trocadas) / len(trocadas) > 0.7
    assert len(achadas - trocadas) <= 3
