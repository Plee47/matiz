import numpy as np
import pytest

from matiz.cie import hex_para_rgb, rgb_para_lab
from matiz.deltae import delta_e_2000
from matiz.limiar import QUADROS, Estimador, Sessao, chance_de_acerto


def observador(limiar, sorte, inclinacao=2.5):
    def responder(rodada):
        viu = sorte.random() < chance_de_acerto(rodada.delta, limiar, inclinacao)
        return rodada.diferente if viu else (rodada.diferente + 1) % QUADROS

    return responder


def test_sem_diferenca_so_resta_o_chute():
    assert chance_de_acerto(0, 2, 2.5) == pytest.approx(1 / QUADROS)
    assert chance_de_acerto(50, 2, 2.5) == pytest.approx(0.97)


def test_so_um_quadro_e_diferente_e_a_diferenca_e_a_informada():
    rodada = Sessao(np.random.default_rng(1)).atual
    iguais = [c for i, c in enumerate(rodada.cores) if i != rodada.diferente]
    assert len(set(iguais)) == 1
    a, b = (rgb_para_lab(hex_para_rgb(c)) for c in (iguais[0], rodada.cores[rodada.diferente]))
    assert delta_e_2000(a, b) == pytest.approx(rodada.delta)
    assert rodada.delta > 0


def test_acertar_baixa_o_limiar_e_errar_sobe():
    acertou, errou = Estimador(), Estimador()
    inicio = acertou.faixa()[1]
    acertou.responder(2, True)
    errou.responder(2, False)
    assert acertou.faixa()[1] < inicio < errou.faixa()[1]


def test_a_faixa_estreita_com_as_respostas():
    sorte = np.random.default_rng(3)
    teste, pessoa = Sessao(sorte), observador(1.5, sorte)
    baixo, _, alto = teste.estimador.faixa()
    while not teste.acabou:
        teste.responder(pessoa(teste.atual))
    novo_baixo, _, novo_alto = teste.estimador.faixa()
    assert novo_alto / novo_baixo < alto / baixo


@pytest.mark.parametrize("limiar", [0.8, 2, 5])
def test_acha_o_limiar_de_quem_responde(limiar):
    achados = []
    for semente in range(25):
        sorte = np.random.default_rng(semente)
        teste, pessoa = Sessao(sorte), observador(limiar, sorte)
        while not teste.acabou:
            teste.responder(pessoa(teste.atual))
        achados.append(teste.estimador.faixa()[1])
    assert limiar / 1.35 < np.median(achados) < limiar * 1.35


def test_nao_aceita_resposta_depois_do_fim():
    teste = Sessao(np.random.default_rng(0), rodadas=1)
    teste.responder(0)
    with pytest.raises(ValueError, match="acabou"):
        teste.responder(0)
