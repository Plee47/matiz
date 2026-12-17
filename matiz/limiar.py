"""A menor diferença de cor que uma pessoa enxerga, medida com poucas perguntas.

Em cada rodada aparecem quatro quadros e um deles é diferente. Quem não vê, chuta, e acerta uma em
quatro: por isso não dá para se enganar dizendo que viu. A próxima pergunta é a que mais deve ensinar,
dado o que já foi respondido (estimativa bayesiana, na linha do QUEST+ de Watson, 2017).

Não é um exame de vista. A tela não é calibrada, e o resultado vale para esta pessoa, nesta tela e
nesta luz.
"""

from dataclasses import dataclass

import numpy as np

from .catalogo import variar
from .cie import lab_para_rgb, rgb_para_hex, rgb_para_lab
from .deltae import delta_e_2000

QUADROS = 4
RODADAS = 14
DESCUIDO = 0.03  # às vezes a pessoa vê e toca no errado
LIMIARES = np.geomspace(0.2, 15, 80)
INCLINACOES = np.array([1.5, 2.5, 4.0])  # quão de repente a diferença aparece
PERGUNTAS = np.geomspace(0.4, 15, 40)


def chance_de_acerto(delta, limiar, inclinacao) -> np.ndarray:
    """Curva de Weibull: no limiar, a pessoa enxerga metade das vezes e chuta o resto."""
    ve = 1 - np.exp(-np.log(2) * (np.asarray(delta, float) / limiar) ** inclinacao)
    chute = 1 / QUADROS
    return chute + (1 - chute - DESCUIDO) * ve


def _duvida(p: np.ndarray) -> np.ndarray:
    return -(p * np.log(p) + (1 - p) * np.log(1 - p))


@dataclass(frozen=True)
class Rodada:
    cores: list[str]
    diferente: int
    delta: float


class Estimador:
    """Guarda o quanto cada limiar ainda é plausível e atualiza a cada resposta."""

    def __init__(self) -> None:
        # Antes da primeira resposta: perto de 2, mas aceitando de 0,5 a 8 sem estranhar.
        ponto = np.exp(-0.5 * (np.log(LIMIARES / 2) / 0.9) ** 2)
        self.peso = np.repeat(ponto[:, None], len(INCLINACOES), axis=1)
        self.peso /= self.peso.sum()

    def _chances(self, delta) -> np.ndarray:
        delta = np.asarray(delta, float)
        return chance_de_acerto(delta[..., None, None], LIMIARES[:, None], INCLINACOES)

    def melhor_pergunta(self) -> float:
        """A diferença cuja resposta mais reduz a dúvida, em média."""
        p = self._chances(PERGUNTAS)
        antes = _duvida((p * self.peso).sum(axis=(1, 2)))
        depois = (_duvida(p) * self.peso).sum(axis=(1, 2))
        return float(PERGUNTAS[np.argmax(antes - depois)])

    def responder(self, delta: float, acertou: bool) -> None:
        p = self._chances(delta)
        self.peso = self.peso * (p if acertou else 1 - p)
        self.peso /= self.peso.sum()

    def curva(self) -> np.ndarray:
        return self.peso.sum(axis=1)

    def faixa(self, dentro: float = 0.8) -> tuple[float, float, float]:
        """O limiar mais central e a faixa que concentra 80% da plausibilidade."""
        soma = np.cumsum(self.curva())
        cortes = [(1 - dentro) / 2, 0.5, (1 + dentro) / 2]
        baixo, meio, alto = (float(LIMIARES[np.searchsorted(soma, c)]) for c in cortes)
        return baixo, meio, alto


class Sessao:
    def __init__(self, sorte: np.random.Generator, rodadas: int = RODADAS) -> None:
        self.sorte, self.rodadas = sorte, rodadas
        self.estimador = Estimador()
        self.feitas: list[tuple[Rodada, bool]] = []
        self.atual = self._sortear()

    @property
    def acabou(self) -> bool:
        return len(self.feitas) >= self.rodadas

    def _sortear(self) -> Rodada:
        alvo = self.estimador.melhor_pergunta()
        while True:
            h, c = self.sorte.uniform(0, 2 * np.pi), self.sorte.uniform(8, 42)
            luz = self.sorte.uniform(38, 78)
            rgb, cabe = lab_para_rgb([luz, c * np.cos(h), c * np.sin(h)])
            if not cabe:
                continue
            lab = rgb_para_lab(rgb)
            outra = variar(lab, alvo, self.sorte)
            # O arredondamento da tela muda a diferença: vale a que saiu, não a pedida.
            delta = float(delta_e_2000(lab, rgb_para_lab(outra)))
            if delta > 0:
                break
        cores = [rgb_para_hex(rgb)] * QUADROS
        diferente = int(self.sorte.integers(QUADROS))
        cores[diferente] = rgb_para_hex(outra)
        return Rodada(cores, diferente, delta)

    def responder(self, escolhido: int) -> bool:
        if self.acabou:
            raise ValueError("o teste já acabou")
        acertou = escolhido == self.atual.diferente
        self.estimador.responder(self.atual.delta, acertou)
        self.feitas.append((self.atual, acertou))
        if not self.acabou:
            self.atual = self._sortear()
        return acertou
