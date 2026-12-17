"""Vale a pena escolher cada pergunta pela resposta anterior?

Sorteia pessoas simuladas, cada uma com um limiar conhecido, e aplica dois testes: o adaptativo e um
com diferenças fixas, espalhadas de 0,5 a 8. Os dois usam a mesma estimativa, então o que muda é só a
escolha das perguntas.

    python scripts/avaliar_teste.py
"""

import json
from pathlib import Path

import numpy as np

from matiz.limiar import Estimador, chance_de_acerto

SAIDA = Path(__file__).resolve().parent.parent / "dados" / "avaliacao_teste.json"
MAXIMO = 24


def erros(adaptativo: bool, pessoas: int, sorte: np.random.Generator) -> tuple[np.ndarray, float]:
    """Erro relativo depois de cada resposta, e quantas faixas de 80% contêm o limiar verdadeiro."""
    tabela, dentro = np.empty((pessoas, MAXIMO)), np.empty((pessoas, MAXIMO))
    for i in range(pessoas):
        limiar = np.exp(sorte.uniform(np.log(0.7), np.log(6)))
        inclinacao = sorte.uniform(1.5, 4)
        fixas = sorte.permutation(np.geomspace(0.5, 8, MAXIMO))
        estimador = Estimador()
        for n in range(MAXIMO):
            delta = estimador.melhor_pergunta() if adaptativo else fixas[n]
            acertou = sorte.random() < chance_de_acerto(delta, limiar, inclinacao)
            estimador.responder(delta, acertou)
            baixo, meio, alto = estimador.faixa()
            tabela[i, n] = abs(np.log(meio / limiar))
            dentro[i, n] = baixo <= limiar <= alto
    return np.exp(np.median(tabela, axis=0)) - 1, dentro.mean(axis=0)


def avaliar(pessoas: int = 2000, semente: int = 2017) -> dict:
    sorte = np.random.default_rng(semente)
    saida = {"pessoas": pessoas}
    for nome, adaptativo in (("adaptativo", True), ("fixo", False)):
        erro, dentro = erros(adaptativo, pessoas, sorte)
        saida[nome] = {
            "erro": [round(float(e), 4) for e in erro],
            "dentro_da_faixa": [round(float(d), 4) for d in dentro],
        }
    return saida


if __name__ == "__main__":
    r = avaliar()
    SAIDA.write_text(json.dumps(r), encoding="utf-8", newline="\n")
    for n in (5, 10, 14, 24):
        a, f = r["adaptativo"], r["fixo"]
        print(
            f"{n:2} perguntas   adaptativo {a['erro'][n - 1]:.0%}   fixo {f['erro'][n - 1]:.0%}"
            f"   faixa contém o certo {a['dentro_da_faixa'][n - 1]:.0%}"
        )
