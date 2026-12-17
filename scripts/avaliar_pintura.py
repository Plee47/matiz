"""A cor nova fica como ficaria se o objeto fosse mesmo pintado?

Na simulação dá para fotografar o mesmo objeto antes e depois de pintar, com a mesma sombra, o mesmo
brilho e ruído novo. A foto de depois é a resposta certa, e cada método tenta chegar nela.

    python scripts/avaliar_pintura.py
"""

import json
from pathlib import Path

import numpy as np

from matiz.cie import hex_para_rgb, lab_para_rgb, rgb_para_lab
from matiz.deltae import delta_e_2000
from matiz.paleta import _curva, _linear, extrair
from matiz.repintar import trocar_cor

SAIDA = Path(__file__).resolve().parent.parent / "dados" / "avaliacao_pintura.json"


def sortear(sorte: np.random.Generator, luz: tuple[float, float]) -> np.ndarray:
    while True:
        h, c = sorte.uniform(0, 2 * np.pi), sorte.uniform(0, 55)
        rgb, cabe = lab_para_rgb([sorte.uniform(*luz), c * np.cos(h), c * np.sin(h)])
        if cabe:
            return rgb


def fotografar(cor, sombra, brilho, sorte) -> np.ndarray:
    linear = _linear(np.asarray(cor, float) / 255) * sombra[:, None] + brilho[:, None]
    imagem = _curva(np.clip(linear, 0, 1)) * 255 + sorte.normal(0, 3, (len(sombra), 3))
    return np.clip(np.rint(imagem), 0, 255)


def chapada(pixels, de, para):
    return np.broadcast_to(np.asarray(para, float), pixels.shape)


def soma_no_lab(pixels, de, para):
    lab = rgb_para_lab(pixels) + rgb_para_lab(para) - rgb_para_lab(de)
    return lab_para_rgb(lab)[0]


def proporcao(pixels, de, para):
    de, para = _linear(np.asarray(de, float) / 255), _linear(np.asarray(para, float) / 255)
    return _curva(np.clip(_linear(pixels / 255) * para / np.maximum(de, 0.004), 0, 1)) * 255


METODOS = {
    "chapada": chapada,
    "soma_no_lab": soma_no_lab,
    "proporcao": proporcao,
    "dicromatico": trocar_cor,
}


def avaliar(cenas: int = 400, pontos: int = 1200, semente: int = 1985) -> dict:
    sorte = np.random.default_rng(semente)
    erros = {nome: {"claro": [], "escuro": []} for nome in [*METODOS, "so_ruido"]}
    for i in range(cenas):
        origem = "escuro" if i % 4 == 0 else "claro"
        antes = sortear(sorte, (12, 28) if origem == "escuro" else (35, 88))
        depois = sortear(sorte, (25, 88))
        sombra = sorte.uniform(sorte.uniform(0.25, 0.8), 1, pontos)
        brilho = np.where(sorte.random(pontos) < 0.1, sorte.uniform(0, 0.35, pontos), 0)
        foto = fotografar(antes, sombra, brilho, sorte)
        certa = rgb_para_lab(fotografar(depois, sombra, brilho, sorte))

        tom = hex_para_rgb(extrair(foto)[0].hex)
        # O tom lido na foto já inclui a sombra média. A cor nova entra com essa mesma sombra.
        media = _linear(tom / 255).sum() / max(_linear(antes / 255).sum(), 1e-6)
        para = _curva(np.clip(_linear(depois / 255) * media, 0, 1)) * 255
        # Duas fotos iguais já diferem pelo ruído: é o menor erro possível.
        outra = rgb_para_lab(fotografar(depois, sombra, brilho, sorte))
        erros["so_ruido"][origem].append(float(delta_e_2000(outra, certa).mean()))
        for nome, metodo in METODOS.items():
            d = delta_e_2000(rgb_para_lab(metodo(foto, tom, para)), certa)
            erros[nome][origem].append(float(d.mean()))
    return {
        "cenas": cenas,
        "metodos": {
            nome: {origem: float(np.median(v)) for origem, v in e.items()}
            for nome, e in erros.items()
        },
    }


if __name__ == "__main__":
    r = avaliar()
    SAIDA.write_text(json.dumps(r, indent=1), encoding="utf-8", newline="\n")
    for nome, m in r["metodos"].items():
        print(f"{nome:14} objeto claro {m['claro']:5.1f}   objeto escuro {m['escuro']:5.1f}")
