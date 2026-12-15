"""Diferença entre cores: o CIEDE2000 da ISO/CIE 11664-6 e o Delta E de 1976, para comparar.

A norma define a conta, não o limite. Dizer que "abaixo de 2 ninguém vê" é uma escolha de quem
usa, e por isso o limite é sempre um parâmetro neste projeto.
"""

import numpy as np


def delta_e_76(lab1, lab2) -> np.ndarray:
    """Distância em linha reta no CIELAB (ISO/CIE 11664-4)."""
    return np.linalg.norm(np.asarray(lab1, float) - np.asarray(lab2, float), axis=-1)


def delta_e_2000(lab1, lab2, kl: float = 1, kc: float = 1, kh: float = 1) -> np.ndarray:
    """CIEDE2000, com as notas de implementação de Sharma, Wu e Dalal (2005)."""
    lab1, lab2 = np.asarray(lab1, float), np.asarray(lab2, float)
    l1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    l2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]

    # 1. Estica o eixo a* perto dos cinzas, onde o olho é mais sensível.
    c_medio = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    g = 0.5 * (1 - np.sqrt(c_medio**7 / (c_medio**7 + 25.0**7)))
    a1, a2 = (1 + g) * a1, (1 + g) * a2
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1 = np.degrees(np.arctan2(b1, a1)) % 360
    h2 = np.degrees(np.arctan2(b2, a2)) % 360

    # 2. Diferenças de luminosidade, croma e matiz. O matiz é um ângulo: 359 e 1 são vizinhos.
    sem_cor = c1 * c2 == 0
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(sem_cor, 0, dh)
    dl, dc = l2 - l1, c2 - c1
    dh_maior = 2 * np.sqrt(c1 * c2) * np.sin(np.radians(dh / 2))

    # 3. Médias, com o mesmo cuidado no matiz.
    l_m, c_m = (l1 + l2) / 2, (c1 + c2) / 2
    soma = h1 + h2
    perto = np.abs(h1 - h2) <= 180
    h_m = np.where(perto, soma / 2, np.where(soma < 360, (soma + 360) / 2, (soma - 360) / 2))
    h_m = np.where(sem_cor, soma, h_m)

    # 4. Pesos: quanto cada diferença conta nesta região do espaço de cor.
    t = (
        1
        - 0.17 * np.cos(np.radians(h_m - 30))
        + 0.24 * np.cos(np.radians(2 * h_m))
        + 0.32 * np.cos(np.radians(3 * h_m + 6))
        - 0.20 * np.cos(np.radians(4 * h_m - 63))
    )
    sl = 1 + 0.015 * (l_m - 50) ** 2 / np.sqrt(20 + (l_m - 50) ** 2)
    sc = 1 + 0.045 * c_m
    sh = 1 + 0.015 * c_m * t

    # 5. Rotação: corrige a região dos azuis, onde croma e matiz se misturam.
    rc = 2 * np.sqrt(c_m**7 / (c_m**7 + 25.0**7))
    rt = -rc * np.sin(np.radians(60 * np.exp(-(((h_m - 275) / 25) ** 2))))

    tl, tc, th = dl / (kl * sl), dc / (kc * sc), dh_maior / (kh * sh)
    return np.sqrt(np.maximum(tl**2 + tc**2 + th**2 + rt * tc * th, 0))


def matriz(lab, formula=delta_e_2000, bloco: int = 200) -> np.ndarray:
    """Todas as cores contra todas, em blocos para não estourar a memória."""
    lab = np.asarray(lab, float)
    saida = np.empty((len(lab), len(lab)), dtype=np.float32)
    for i in range(0, len(lab), bloco):
        saida[i : i + bloco] = formula(lab[i : i + bloco, None, :], lab[None, :, :])
    return saida
