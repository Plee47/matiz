import pytest

from matiz.ambiente import Base, resumir
from matiz.catalogo import ler
from matiz.paleta import Tom


@pytest.fixture
def base():
    b = Base()
    b.guardar("Sala", "Sofá", [Tom("#2a5aa0", 0.8), Tom("#f0ece4", 0.2)], "2026-12-15")
    b.guardar("Sala", "Almofada", [Tom("#2d5ca2", 1)])
    b.guardar("Cozinha", "", [Tom("#c0392b", 1)])
    return b


def test_organiza_por_ambiente_sem_repetir_por_maiuscula(base):
    assert base.guardar("  sala ", "Tapete", [Tom("#808080", 1)]).ambiente == "Sala"
    assert base.ambientes() == ["Sala", "Cozinha"]
    assert [i.nome for i in base.de("Sala")] == ["Sofá", "Almofada", "Tapete"]


def test_sem_nome_usa_o_nome_da_cor(base):
    assert base.de("Cozinha")[0].nome == "Vermelho"


def test_recusa_sem_ambiente_ou_sem_cor(base):
    with pytest.raises(ValueError, match="ambiente"):
        base.guardar(" ", "Sofá", [Tom("#808080", 1)])
    with pytest.raises(ValueError, match="cor"):
        base.guardar("Sala", "Sofá", [])


def test_acha_cor_parecida_ja_guardada(base):
    achadas = base.parecidas("#2a5aa0")
    assert [i.nome for i, _ in achadas] == ["Sofá", "Almofada"]
    assert Base().parecidas("#2a5aa0") == []


def test_apagar_e_numero_que_nao_se_repete_entre_os_que_ficam(base):
    base.apagar(1)
    assert base.guardar("Sala", "Mesa", [Tom("#8b5a2b", 1)]).id == 4


def test_json_ida_e_volta(base):
    assert Base.de_json(base.para_json()) == base


def test_json_com_cor_invalida_e_recusado(base):
    with pytest.raises(ValueError, match="cor inválida"):
        Base.de_json(base.para_json().replace("#c0392b", "url(x)"))


def test_csv_entra_na_analise_do_catalogo(base, tmp_path):
    arquivo = tmp_path / "casa.csv"
    arquivo.write_text(base.para_csv(), encoding="utf-8")
    assert [(c.codigo, c.hex) for c in ler(arquivo)][:2] == [("1-1", "#2a5aa0"), ("1-2", "#f0ece4")]


def test_resumo_do_ambiente(base):
    r = resumir(base.de("Sala"))
    assert r["partes"]["frias"] == pytest.approx(0.9)
    assert r["partes"]["neutras"] == pytest.approx(0.1)
    assert sum(p for _, p in r["tons"]) == pytest.approx(1)
    assert [(a.nome, b.nome) for a, b, _ in r["pares"]] == [("Sofá", "Almofada")]
    with pytest.raises(ValueError):
        resumir([])
