"""Deixa as fotos do COCO prontas para o treino e para a medição.

Cada foto é reduzida e ganha dois mapas: o grupo de cada pixel e a parte (objeto ou superfície) a
que ele pertence. As fotos são divididas uma vez só em treino, validação e teste.

    python -m treino.preparar C:/dados-coco C:/dados-coco/cena
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from matiz.cena import SEM_ROTULO, grupo_de

LADO = 512  # lado maior da foto reduzida
TESTE = VALIDACAO = 500


def dividir(codigos: list[int], semente: int = 0) -> dict[str, list[int]]:
    ordem = np.random.default_rng(semente).permutation(sorted(codigos)).tolist()
    return {
        "teste": sorted(ordem[:TESTE]),
        "validacao": sorted(ordem[TESTE : TESTE + VALIDACAO]),
        "treino": sorted(ordem[TESTE + VALIDACAO :]),
    }


def preparar(coco: Path, saida: Path) -> None:
    dados = json.loads((coco / "annotations/panoptic_val2017.json").read_text(encoding="utf-8"))
    categorias = {c["id"]: c for c in dados["categories"]}
    for pasta in ("fotos", "grupos", "partes"):
        (saida / pasta).mkdir(parents=True, exist_ok=True)
    lista = {}
    for n, marcada in enumerate(dados["annotations"]):
        codigo = marcada["image_id"]
        foto = Image.open(coco / "val2017" / f"{codigo:012d}.jpg").convert("RGB")
        cores = np.asarray(
            Image.open(coco / "annotations/panoptic_val2017" / marcada["file_name"]), np.uint32
        )
        numero = cores[..., 0] + 256 * cores[..., 1] + 65536 * cores[..., 2]
        grupos = np.full(numero.shape, SEM_ROTULO, np.uint8)
        partes = np.zeros(numero.shape, np.uint8)
        descricao = []
        for i, parte in enumerate(marcada["segments_info"][:254], start=1):
            categoria = categorias[parte["category_id"]]
            onde = numero == parte["id"]
            grupos[onde] = grupo_de(categoria["name"])
            partes[onde] = i
            descricao.append(
                {
                    "parte": i,
                    "categoria": categoria["name"],
                    "objeto": bool(categoria["isthing"]),
                    "varios": bool(parte["iscrowd"]),
                }
            )
        escala = LADO / max(foto.size)
        tamanho = (round(foto.width * escala), round(foto.height * escala))
        foto.resize(tamanho, Image.LANCZOS).save(saida / "fotos" / f"{codigo}.jpg", quality=92)
        Image.fromarray(grupos).resize(tamanho, Image.NEAREST).save(
            saida / "grupos" / f"{codigo}.png"
        )
        Image.fromarray(partes).resize(tamanho, Image.NEAREST).save(
            saida / "partes" / f"{codigo}.png"
        )
        lista[codigo] = descricao
        if n % 500 == 0:
            print(n, "fotos", flush=True)
    (saida / "partes.json").write_text(json.dumps(lista), encoding="utf-8")
    (saida / "divisao.json").write_text(json.dumps(dividir(list(lista))), encoding="utf-8")


if __name__ == "__main__":
    preparar(Path(sys.argv[1]), Path(sys.argv[2]))
