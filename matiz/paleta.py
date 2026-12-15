"""As cores de um objeto fotografado, a partir dos pixels dele.

O mesmo objeto aparece mais claro de um lado e mais escuro do outro, então contar pixels iguais não
funciona. O caminho é agrupar em excesso com k-means no CIELAB e depois juntar os grupos que o olho
leria como a mesma cor. Assim a quantidade de cores sai dos dados, sem ser escolhida antes.
"""

from dataclasses import dataclass

import numpy as np

from .cie import lab_para_rgb, rgb_para_hex, rgb_para_lab
from .deltae import delta_e_2000

GRUPOS = 8
JUNTAR = 9.0  # abaixo desta diferença, dois grupos são a mesma cor
PESO_LUZ = 2.0  # kL do CIEDE2000: sombra muda a luminosidade, então ela conta metade
MINIMO = 0.06  # grupo menor que isto é borda, reflexo ou ruído


@dataclass(frozen=True)
class Tom:
    hex: str
    parte: float


def _linear(v: np.ndarray) -> np.ndarray:
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _curva(v: np.ndarray) -> np.ndarray:
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def ganhos_do_branco(rgb) -> np.ndarray:
    """O que falta a cada canal para uma folha branca, vista nesta luz, ficar neutra.

    Corrige o tom da luz, não a claridade: a câmera muda a exposição sozinha a todo instante, e uma
    correção de claridade feita agora estaria errada no quadro seguinte.
    """
    folha = _linear(np.median(np.asarray(rgb, float).reshape(-1, 3), axis=0) / 255)
    if folha.min() < 0.02:
        raise ValueError("escuro demais para servir de branco")
    luz = folha @ [0.2126729, 0.7151522, 0.0721750]
    ganhos = luz / folha
    if ganhos.max() > 4 or ganhos.min() < 0.25:
        raise ValueError("colorido demais para servir de branco")
    return ganhos


def equilibrar(rgb, ganhos) -> np.ndarray:
    linear = _linear(np.asarray(rgb, float) / 255) * ganhos
    return _curva(np.clip(linear, 0, 1)) * 255


def agrupar(pontos: np.ndarray, k: int, sorte: np.random.Generator, voltas: int = 12):
    """k-means com início espalhado (k-means++). Devolve os centros e o grupo de cada ponto."""
    centros = [pontos[sorte.integers(len(pontos))]]
    perto = ((pontos - centros[0]) ** 2).sum(axis=1)
    while len(centros) < k and perto.sum() > 1e-9:
        centros.append(pontos[sorte.choice(len(pontos), p=perto / perto.sum())])
        perto = np.minimum(perto, ((pontos - centros[-1]) ** 2).sum(axis=1))
    centros = np.array(centros)
    for _ in range(voltas):
        grupo = ((pontos[:, None] - centros[None]) ** 2).sum(axis=2).argmin(axis=1)
        novos = np.array(
            [
                pontos[grupo == g].mean(axis=0) if (grupo == g).any() else centros[g]
                for g in range(len(centros))
            ]
        )
        if np.allclose(novos, centros, atol=0.05):
            break
        centros = novos
    return centros, grupo


def extrair(
    rgb,
    juntar: float = JUNTAR,
    peso_luz: float = PESO_LUZ,
    maximo: int = 5,
    amostra: int = 1500,
    semente: int = 0,
) -> list[Tom]:
    """As cores principais, da maior para a menor, e a parte do objeto que cada uma ocupa."""
    rgb = np.asarray(rgb, float).reshape(-1, 3)
    if len(rgb) == 0:
        return []
    sorte = np.random.default_rng(semente)
    if len(rgb) > amostra:
        rgb = rgb[sorte.choice(len(rgb), amostra, replace=False)]
    lab = rgb_para_lab(rgb)
    centros, grupo = agrupar(lab, min(GRUPOS, len(lab)), sorte)
    tamanhos = np.bincount(grupo, minlength=len(centros)).astype(float)
    centros, tamanhos = centros[tamanhos > 0], tamanhos[tamanhos > 0]

    # Junta sempre o par mais parecido e recalcula, até não sobrar par abaixo do limite.
    while len(centros) > 1:
        d = delta_e_2000(centros[:, None], centros[None], kl=peso_luz)
        np.fill_diagonal(d, np.inf)
        i, j = np.unravel_index(d.argmin(), d.shape)
        if d[i, j] >= juntar:
            break
        total = tamanhos[i] + tamanhos[j]
        centros[i] = (centros[i] * tamanhos[i] + centros[j] * tamanhos[j]) / total
        tamanhos[i] = total
        centros, tamanhos = np.delete(centros, j, axis=0), np.delete(tamanhos, j)

    partes = tamanhos / tamanhos.sum()
    ordem = [i for i in np.argsort(-partes) if partes[i] >= MINIMO][:maximo]
    soma = partes[ordem].sum()
    return [
        Tom(rgb_para_hex(lab_para_rgb(centros[i])[0]), round(float(partes[i] / soma), 3))
        for i in ordem
    ]
