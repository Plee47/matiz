"""Troca a cor de um objeto numa foto, mantendo a sombra, o brilho e a textura.

Usa o modelo dicromático de reflexão (Shafer, 1985). A luz que sai de uma superfície tem duas
partes: uma tem a cor do material e muda com a sombra, a outra é o brilho, que tem a cor da luz.
Para cada pixel, a conta separa as duas, troca só a cor do material e soma o brilho de volta.
"""

import numpy as np

from .cie import hex_para_rgb, rgb_para_lab
from .deltae import delta_e_2000
from .paleta import PESO_LUZ, Tom, _curva, _linear

# O tom lido já é o de uma sombra média, então um pixel bem iluminado passa pouco de 1. O que passa
# muito disso não é luz no material, é brilho.
SOMBRA_MAXIMA = 1.6


def trocar_cor(rgb, de, para) -> np.ndarray:
    """Pixels (n, 3) que eram da cor `de` passam a ser da cor `para`, na mesma luz."""
    pixel = _linear(np.asarray(rgb, float) / 255)
    material = _linear(np.asarray(de, float) / 255)
    novo = _linear(np.asarray(para, float) / 255)

    # Mínimos quadrados: pixel = sombra * material + brilho * branco.
    mm, mb, bb = material @ material + 1e-6, material.sum(), 3.0
    pm, pb = pixel @ material, pixel.sum(axis=1)
    folga = mm * bb - mb**2
    if folga < 0.03 * mm * bb:
        sombra = pm / mm  # material cinza: as duas partes têm a mesma cor e não se separam
    else:
        sombra = (pm * bb - pb * mb) / folga
        brilho = (pb * mm - pm * mb) / folga
        sombra = np.where((brilho < 0) | (sombra < 0), pm / mm, sombra)
    sombra = np.clip(sombra, 0, SOMBRA_MAXIMA)
    brilho = np.maximum((pb - sombra * mb) / bb, 0)

    pintado = sombra[:, None] * novo + brilho[:, None]
    return _curva(np.clip(pintado, 0, 1)) * 255


def mesmo_material(tons: list[Tom], qual: int, limite: float = 10) -> list[int]:
    """Os tons que são só o tom escolhido numa sombra mais funda. Eles levam a mesma tinta."""
    rgb = np.array([hex_para_rgb(t.hex) for t in tons])
    linear = _linear(rgb / 255)
    escolhido = linear[qual]
    sombra = linear @ escolhido / (escolhido @ escolhido + 1e-6)
    previsto = _curva(np.clip(sombra[:, None] * escolhido, 0, 1)) * 255
    d = delta_e_2000(rgb_para_lab(rgb), rgb_para_lab(previsto))
    return [i for i in range(len(tons)) if i == qual or (d[i] < limite and sombra[i] < 1)]


def _suavizar(mapa: np.ndarray, raio: int) -> np.ndarray:
    """Média em volta de cada pixel, para a borda da tinta não ficar serrilhada."""
    for eixo in (0, 1):
        borda = [(raio + 1, raio) if e == eixo else (0, 0) for e in (0, 1)]
        soma = np.cumsum(np.pad(mapa, borda, mode="edge"), axis=eixo)
        n = mapa.shape[eixo]
        maior, menor = (
            np.take(soma, np.arange(n) + passo, axis=eixo) for passo in (2 * raio + 1, 0)
        )
        mapa = (maior - menor) / (2 * raio + 1)
    return mapa


def onde_pintar(imagem, dentro, tons: list[Tom], qual: int, raio: int = 1) -> np.ndarray:
    """Quanto de tinta vai em cada pixel, de 0 a 1: só onde o objeto tem o tom escolhido."""
    imagem, dentro = np.asarray(imagem, float), np.asarray(dentro, bool)
    mapa = np.zeros(dentro.shape)
    if not dentro.any():
        return mapa
    lab = rgb_para_lab(imagem[dentro])
    centros = rgb_para_lab(np.array([hex_para_rgb(t.hex) for t in tons]))
    d = delta_e_2000(lab[:, None], centros[None], kl=PESO_LUZ)
    mapa[dentro] = np.isin(d.argmin(axis=1), mesmo_material(tons, qual))
    return _suavizar(mapa, raio)


def repintar(imagem, tinta, de, para) -> np.ndarray:
    """A imagem (altura, largura, 3) com a cor `de` trocada por `para` onde o mapa tem tinta."""
    imagem = np.asarray(imagem)
    onde = tinta > 0
    saida = imagem.copy()
    antes, peso = imagem[onde].astype(float), tinta[onde][:, None]
    saida[onde] = np.rint(antes * (1 - peso) + trocar_cor(antes, de, para) * peso)
    return saida
