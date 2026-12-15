import numpy as np
import pytest

from matiz.catalogo import gravar, lab_de, ler, simular, variar
from matiz.cie import rgb_para_lab
from matiz.deltae import delta_e_2000


@pytest.fixture(scope="module")
def cores():
    return simular(400)


def test_a_mesma_semente_gera_o_mesmo_catalogo(cores):
    assert simular(400) == cores
    assert simular(400, semente=1) != cores


def test_codigos_unicos_e_quantidades_validas(cores):
    assert len({c.codigo for c in cores}) == 400
    assert all(c.vendas >= 0 and c.estoque >= 0 for c in cores)


def test_repetidas_ficam_perto_da_origem(cores):
    por_codigo = {c.codigo: c for c in cores}
    pares = [
        (c, por_codigo[c.origem])
        for c in cores
        if c.origem and not c.erro and not por_codigo[c.origem].erro
    ]
    d = delta_e_2000(lab_de([p[0] for p in pares]), lab_de([p[1] for p in pares]))
    assert len(pares) > 60
    assert np.median(d) < 2


@pytest.mark.parametrize("alvo", [1, 2, 4])
def test_variar_acerta_a_distancia_pedida(alvo):
    lab = rgb_para_lab([120, 140, 160])
    sorte = np.random.default_rng(0)
    d = [float(delta_e_2000(lab, rgb_para_lab(variar(lab, alvo, sorte)))) for _ in range(50)]
    assert np.mean(d) == pytest.approx(alvo, abs=0.15)


def test_gravar_e_ler(cores, tmp_path):
    gravar(cores, tmp_path / "c.csv")
    assert ler(tmp_path / "c.csv") == cores


def test_csv_com_problema_diz_onde(tmp_path):
    arquivo = tmp_path / "c.csv"
    arquivo.write_text("codigo,nome\n1,Azul\n", encoding="utf-8")
    with pytest.raises(ValueError, match="faltam colunas no CSV: hex"):
        ler(arquivo)
    arquivo.write_text("codigo,nome,hex\n1,Azul,#0000ff\n2,Verde,verde\n", encoding="utf-8")
    with pytest.raises(ValueError, match="linha 3: cor inválida"):
        ler(arquivo)
