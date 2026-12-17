import csv

import pytest

from matiz.__main__ import principal
from matiz.catalogo import Cor, gravar, simular
from matiz.relatorio import analisar, curvas

CORES = [
    Cor("1", "Azul A", "#2060c0", vendas=10, estoque=5),
    Cor("2", "Azul B", "#2161c0", vendas=90, estoque=15),
    Cor("3", "Verde A", "#308050", vendas=100, estoque=20),
    Cor("4", "Verde B", "#000000", vendas=7, estoque=7),
]


def test_fica_a_que_vende_mais_e_a_pendente_nao_entra():
    r = analisar(CORES)
    assert (r["total"], r["medidas"], r["com_irma"], r["sobram"]) == (4, 3, 2, 1)
    assert r["estoque_nas_que_sobram"] == pytest.approx(5 / 40)
    assert r["vendas_nas_que_sobram"] == pytest.approx(10 / 200)


def test_catalogo_sem_cor_valida():
    with pytest.raises(ValueError, match="pelo menos duas cores"):
        analisar(CORES[3:])


def test_curvas_crescem_com_o_limite():
    c = curvas(simular(300))
    assert c["com_irma"] == sorted(c["com_irma"])
    assert all(s < i for s, i in zip(c["sobram"], c["com_irma"], strict=True) if i)
    assert c["formula_76"]["achados"] <= c["formula_76"]["pares"]


def test_terminal(tmp_path, capsys):
    catalogo, saida = str(tmp_path / "c.csv"), tmp_path / "s.csv"
    gravar(CORES, catalogo)
    assert principal(["analisar", catalogo, "--saida", str(saida)]) == 0
    assert "1 sobram (33%); ficam 2" in capsys.readouterr().out
    linhas = list(csv.DictReader(saida.open(encoding="utf-8-sig")))
    assert [(x["codigo"], x["substituta"]) for x in linhas] == [("1", "2")]
    assert principal(["conferir", "#2060c1", catalogo]) == 0
    assert "usar a existente" in capsys.readouterr().out
    assert principal(["conferir", "azul", catalogo]) == 1
    assert "cor inválida" in capsys.readouterr().err


def test_fusoes_do_espaco_batem_com_as_que_sobram():
    c = curvas(simular(300))
    espaco = c["espaco"]
    for limite, sobram in zip(c["limites"], c["sobram"], strict=True):
        degrau = round(limite / espaco["passo"], 6)
        if degrau != int(degrau):
            continue
        ultima = [[para for k, para in m if k <= degrau][-1:] for m in espaco["mudancas"]]
        assert sum(bool(u) and u[0] != i for i, u in enumerate(ultima)) == sobram
