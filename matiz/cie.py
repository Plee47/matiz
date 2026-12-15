"""Da cor da tela (sRGB) para o CIELAB, o espaço em que a diferença de cor é medida.

O caminho é sRGB -> XYZ -> L*a*b*. O primeiro passo segue a IEC 61966-2-1; o segundo, a
ISO/CIE 11664-4. O branco de referência é o D65 com o observador de 2 graus, o do próprio sRGB.

Todas as funções aceitam uma cor (3,) ou várias (..., 3).
"""

import re

import numpy as np

RGB_PARA_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ]
)
XYZ_PARA_RGB = np.linalg.inv(RGB_PARA_XYZ)
# O branco é a soma das linhas: assim o RGB 255,255,255 dá exatamente a* = b* = 0.
BRANCO_D65 = RGB_PARA_XYZ.sum(axis=1)

_LIMIAR = (6 / 29) ** 3
_INCLINACAO = (29 / 6) ** 2 / 3


def hex_para_rgb(texto: str) -> np.ndarray:
    limpo = texto.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", limpo):
        raise ValueError(f"cor inválida: {texto!r} (use o formato #RRGGBB)")
    return np.array([int(limpo[i : i + 2], 16) for i in (0, 2, 4)])


def rgb_para_hex(rgb) -> str:
    return "#" + "".join(f"{int(c):02x}" for c in rgb)


def rgb_para_xyz(rgb) -> np.ndarray:
    v = np.asarray(rgb, dtype=float) / 255
    linear = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return linear @ RGB_PARA_XYZ.T


def xyz_para_lab(xyz) -> np.ndarray:
    t = np.asarray(xyz, dtype=float) / BRANCO_D65
    f = np.where(t > _LIMIAR, np.cbrt(t), _INCLINACAO * t + 4 / 29)
    x, y, z = f[..., 0], f[..., 1], f[..., 2]
    return np.stack([116 * y - 16, 500 * (x - y), 200 * (y - z)], axis=-1)


def rgb_para_lab(rgb) -> np.ndarray:
    return xyz_para_lab(rgb_para_xyz(rgb))


def lab_para_rgb(lab) -> tuple[np.ndarray, np.ndarray]:
    """Devolve o RGB inteiro mais próximo e se a cor cabe no sRGB, sem precisar de corte."""
    lab = np.asarray(lab, dtype=float)
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], axis=-1)
    xyz = np.where(f > 6 / 29, f**3, (f - 4 / 29) / _INCLINACAO) * BRANCO_D65
    linear = xyz @ XYZ_PARA_RGB.T
    cabe = np.all((linear >= -1e-4) & (linear <= 1 + 1e-4), axis=-1)
    linear = np.clip(linear, 0, 1)
    v = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    return np.rint(v * 255).astype(int), cabe
