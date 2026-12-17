"""Cores do catálogo para experimentar num ambiente, a partir das que já estão nele.

São relações clássicas do círculo de cores, não um gosto aprendido: cada sugestão diz qual regra a
gerou, e a escolha continua com quem vai morar no lugar.
"""

import numpy as np

from .catalogo import Cor
from .cie import hex_para_rgb, rgb_para_lab
from .deltae import delta_e_2000
from .nomes import croma_e_matiz
from .paleta import Tom

# nome da regra: (giro do matiz em graus, fator da croma, mudança de luminosidade)
REGRAS = {
    "mais clara": (0, 0.7, 20),
    "mais escura": (0, 0.9, -20),
    "vizinha": (40, 1, 0),
    "vizinha do outro lado": (-40, 1, 0),
    "oposta": (180, 0.9, 0),
    "neutra": (0, 0.08, 25),
}
CROMA_NEUTRA = 10
CROMA_DE_PARTIDA = 34  # para sugerir cor onde só há cinza, branco e preto


def ponto_de_partida(tons: list[Tom]) -> np.ndarray:
    """A cor que manda: a maior entre as coloridas, ou a maior de todas se não houver colorida."""
    lab = [rgb_para_lab(hex_para_rgb(t.hex)) for t in tons]
    coloridas = [x for x in lab if croma_e_matiz(x)[0] >= CROMA_NEUTRA]
    return (coloridas or lab)[0]


def alvos(tons: list[Tom]) -> dict[str, np.ndarray]:
    base = ponto_de_partida(tons)
    croma, matiz = croma_e_matiz(base)
    if croma < CROMA_NEUTRA:
        # Num ambiente neutro não há matiz para girar: oferece uma volta pelo círculo.
        giros = {"quente": 45, "amarela": 88, "verde": 150, "azul": 265, "rosa": 5}
        luz = float(np.clip(base[0], 45, 70))
        return {nome: _polar(luz, CROMA_DE_PARTIDA, h) for nome, h in giros.items()}
    saida = {}
    for nome, (giro, fator, luz) in REGRAS.items():
        nova = float(np.clip(base[0] + luz, 10, 94))
        # Não há cor mais escura que o preto nem mais clara que o branco: a regra fica de fora.
        if nome.startswith("mais ") and abs(nova - base[0]) < 10:
            continue
        saida[nome] = _polar(nova, croma * fator, matiz + giro)
    return saida


def _polar(luz: float, croma: float, matiz: float) -> np.ndarray:
    h = np.radians(matiz)
    return np.array([luz, croma * np.cos(h), croma * np.sin(h)])


def sugerir(tons: list[Tom], cores: list[Cor], lab: np.ndarray) -> list[tuple[str, Cor]]:
    """Para cada regra, a cor do catálogo mais próxima do alvo, sem repetir."""
    usadas: set[int] = set()
    saida = []
    for nome, alvo in alvos(tons).items():
        for i in np.argsort(delta_e_2000(alvo, lab), kind="stable"):
            if int(i) not in usadas:
                usadas.add(int(i))
                saida.append((nome, cores[i]))
                break
    return saida
