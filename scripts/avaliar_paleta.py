"""Quanto dá para confiar na paleta tirada de uma foto?

Monta objetos de cor conhecida e estraga a imagem como uma câmera estragaria: sombra de um lado,
ruído do sensor e o tom da luz da casa. Depois compara o que cada método encontra com a resposta
certa. São cenas simuladas: medem o método, não a câmera de um celular específico.

    python scripts/avaliar_paleta.py
"""

import json
from pathlib import Path

import numpy as np

from matiz.cie import hex_para_rgb, lab_para_rgb, rgb_para_lab
from matiz.deltae import delta_e_2000
from matiz.paleta import _curva, _linear, agrupar, equilibrar, extrair, ganhos_do_branco

SAIDA = Path(__file__).resolve().parent.parent / "dados" / "avaliacao_paleta.json"
LUZES = {
    "dia": np.array([1.0, 1.0, 1.0]),
    "lampada_quente": np.array([1.18, 1.0, 0.66]),
    "lampada_fria": np.array([0.92, 1.0, 1.12]),
}


def cores_distintas(quantas: int, sorte: np.random.Generator) -> np.ndarray:
    """Cores a pelo menos 12 de diferença uma da outra."""
    cores: list[np.ndarray] = []
    while len(cores) < quantas:
        h, c = sorte.uniform(0, 2 * np.pi), sorte.uniform(0, 55)
        rgb, cabe = lab_para_rgb([sorte.uniform(25, 88), c * np.cos(h), c * np.sin(h)])
        lab = rgb_para_lab(rgb)
        if cabe and all(delta_e_2000(lab, rgb_para_lab(o)) > 12 for o in cores):
            cores.append(rgb)
    return np.array(cores)


def fotografar(rgb, luz, sombra, sorte) -> np.ndarray:
    linear = _linear(np.asarray(rgb, float) / 255) * luz * sombra
    imagem = _curva(np.clip(linear, 0, 1)) * 255 + sorte.normal(0, 4, np.shape(rgb))
    return np.clip(np.rint(imagem), 0, 255)


def cena(sorte: np.random.Generator, luz: np.ndarray):
    cores = cores_distintas(int(sorte.integers(1, 5)), sorte)
    partes = 0.12 + (1 - 0.12 * len(cores)) * sorte.dirichlet(np.ones(len(cores)))
    qual = sorte.choice(len(cores), 4000, p=partes / partes.sum())
    sombra = sorte.uniform(sorte.uniform(0.25, 0.8), 1.0, (4000, 1))
    folha = fotografar(np.full((300, 3), 244), luz, 0.9, sorte)
    return cores, fotografar(cores[qual], luz, sombra, sorte), folha


def media(pixels):
    return pixels.mean(axis=0, keepdims=True)


def quatro_fixos(pixels):
    lab = rgb_para_lab(pixels[:1500])
    centros, _ = agrupar(lab, 4, np.random.default_rng(0))
    return lab_para_rgb(centros)[0]


def com_extrair(**opcoes):
    return lambda pixels: np.array([hex_para_rgb(t.hex) for t in extrair(pixels, **opcoes)])


METODOS = {
    "media": media,
    "quatro_fixos": quatro_fixos,
    "paleta_sem_ajuste_de_sombra": com_extrair(peso_luz=1),
    "paleta": com_extrair(),
}


def medir(achadas, certas) -> tuple[float, bool]:
    """Erro médio de cada cor certa até a achada mais próxima, e se a quantidade bateu."""
    d = delta_e_2000(rgb_para_lab(certas)[:, None], rgb_para_lab(achadas)[None])
    return float(d.min(axis=1).mean()), len(achadas) == len(certas)


def avaliar(cenas: int = 400, semente: int = 2000) -> dict:
    sorte = np.random.default_rng(semente)
    base = [cena(sorte, LUZES["dia"]) for _ in range(cenas)]
    metodos = {}
    for nome, metodo in METODOS.items():
        erros, acertos = zip(*(medir(metodo(p), c) for c, p, _ in base), strict=True)
        metodos[nome] = {"erro": float(np.median(erros)), "quantidade_certa": np.mean(acertos)}

    luzes = {}
    for nome, luz in LUZES.items():
        sem, com = [], []
        for _ in range(cenas):
            certas, pixels, folha = cena(sorte, luz)
            sem.append(medir(METODOS["paleta"](pixels), certas)[0])
            corrigida = equilibrar(pixels, ganhos_do_branco(folha))
            com.append(medir(METODOS["paleta"](corrigida), certas)[0])
        luzes[nome] = {
            "sem_folha": float(np.median(sem)),
            "com_folha": float(np.median(com)),
            "com_folha_p90": float(np.quantile(com, 0.9)),
        }
    return {"cenas": cenas, "metodos": metodos, "luzes": luzes}


if __name__ == "__main__":
    r = avaliar()
    SAIDA.write_text(json.dumps(r, indent=1), encoding="utf-8", newline="\n")
    for nome, m in r["metodos"].items():
        print(f"{nome:30} erro {m['erro']:5.1f}   quantidade certa {m['quantidade_certa']:.0%}")
    for nome, m in r["luzes"].items():
        print(
            f"{nome:30} sem folha {m['sem_folha']:5.1f}   com folha {m['com_folha']:5.1f}"
            f"   90% abaixo de {m['com_folha_p90']:.1f}"
        )
