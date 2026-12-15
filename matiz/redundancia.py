"""Quantas cores do catálogo são, na prática, a mesma cor?

A pergunta tem duas respostas, e é fácil confundir uma com a outra:

- quantas cores têm uma irmã: existe pelo menos outra a menos do limite;
- quantas cores sobram: as que podem sair sem que nenhuma fique longe de quem a substitui.

Num par de irmãs, as duas têm irmã, mas só uma sobra. A segunda resposta é sempre menor, e é ela
que diz quanto o catálogo pode encolher.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Resumo:
    limite: float
    total: int
    com_irma: int
    sobram: int

    @property
    def distintas(self) -> int:
        return self.total - self.sobram


def distancia_da_irma(distancias: np.ndarray) -> np.ndarray:
    """Distância de cada cor até a mais parecida com ela."""
    d = np.array(distancias, copy=True)
    np.fill_diagonal(d, np.inf)
    return d.min(axis=1)


def representantes(distancias: np.ndarray, limite: float, ordem=None) -> np.ndarray:
    """Para cada cor, o índice da que fica no lugar dela (ela mesma, se ficar).

    Percorre as cores na ordem dada. Se já houver uma representante a menos do limite, a cor se
    junta à mais próxima; senão, vira representante. Assim toda cor retirada tem uma substituta
    dentro do limite, o que o agrupamento em cadeia não garante.
    """
    n = len(distancias)
    ordem = np.arange(n) if ordem is None else np.asarray(ordem)
    destino = np.empty(n, dtype=int)
    ficam: list[int] = []
    for i in ordem:
        if ficam:
            d = distancias[i, ficam]
            j = int(np.argmin(d))
            if d[j] < limite:
                destino[i] = ficam[j]
                continue
        ficam.append(int(i))
        destino[i] = i
    return destino


def em_cadeia(distancias: np.ndarray, limite: float) -> np.ndarray:
    """Agrupa juntando vizinha de vizinha. Serve só para mostrar por que não usar.

    Se A parece com B e B parece com C, A e C caem no mesmo grupo mesmo sendo diferentes.
    """
    n = len(distancias)
    grupo = np.full(n, -1)
    for inicio in range(n):
        if grupo[inicio] >= 0:
            continue
        grupo[inicio] = inicio
        fila = [inicio]
        while fila:
            novas = np.flatnonzero((distancias[fila.pop()] < limite) & (grupo < 0))
            grupo[novas] = inicio
            fila.extend(novas.tolist())
    return grupo


def resumir(distancias: np.ndarray, limite: float, ordem=None) -> Resumo:
    destino = representantes(distancias, limite, ordem)
    return Resumo(
        limite=limite,
        total=len(destino),
        com_irma=int((distancia_da_irma(distancias) < limite).sum()),
        sobram=int((destino != np.arange(len(destino))).sum()),
    )


def acumulo(distancias: np.ndarray, limite: float) -> np.ndarray:
    """Tamanho do catálogo, pedido a pedido, se cada cor nova fosse conferida ao chegar."""
    destino = representantes(distancias, limite)
    return np.cumsum(destino == np.arange(len(destino)))
