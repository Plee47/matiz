"""Passa as fotos de teste pelos dois modelos que a câmera usa hoje e guarda o que eles devolvem.

O reconhecimento roda como no site: mesma nota mínima, mesmo máximo de objetos, sem pessoas. O
recorte recebe um toque no meio de cada coisa marcada à mão.

    python -m treino.medir_camera C:/dados-coco/cena C:/dados-coco/modelos
"""

import sys
from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as tarefas
from mediapipe.tasks.python.components.containers.keypoint import NormalizedKeypoint
from mediapipe.tasks.python.vision import (
    InteractiveSegmenter,
    InteractiveSegmenterOptions,
    InteractiveSegmenterRegionOfInterest,
    ObjectDetector,
    ObjectDetectorOptions,
)

from treino.comum import Fotos, para_medir, ponto_dentro


def _modelo(pasta: Path, nome: str):
    return tarefas.BaseOptions(model_asset_buffer=(pasta / nome).read_bytes())


def medir(pasta: Path, modelos: Path) -> None:
    fotos = Fotos(pasta)
    saida = pasta / "camera"
    saida.mkdir(exist_ok=True)
    detector = ObjectDetector.create_from_options(
        ObjectDetectorOptions(
            base_options=_modelo(modelos, "efficientdet_lite0.tflite"),
            score_threshold=0.35,
            max_results=8,
            category_denylist=["person"],
        )
    )
    recortador = InteractiveSegmenter.create_from_options(
        InteractiveSegmenterOptions(
            base_options=_modelo(modelos, "magic_touch.tflite"),
            output_category_mask=True,
            output_confidence_masks=False,
        )
    )
    ponto = InteractiveSegmenterRegionOfInterest.Format.KEYPOINT
    for n, codigo in enumerate(fotos.divisao["teste"]):
        foto = np.ascontiguousarray(fotos.foto(codigo))
        altura, largura = foto.shape[:2]
        imagem = mp.Image(image_format=mp.ImageFormat.SRGB, data=foto)
        achados = detector.detect(imagem).detections
        caixas = [
            (c.origin_x, c.origin_y, c.width, c.height) for c in (a.bounding_box for a in achados)
        ]
        guardar = {
            "caixas": np.array(caixas, float).reshape(-1, 4),
            "nomes": np.array([a.categories[0].category_name for a in achados]),
        }
        for chave, _, mascara in para_medir(fotos, codigo):
            x, y = ponto_dentro(mascara)
            onde = InteractiveSegmenterRegionOfInterest(
                format=ponto, keypoint=NormalizedKeypoint(x / largura, y / altura)
            )
            mapa = recortador.segment(imagem, onde).category_mask.numpy_view()
            guardar[chave] = np.packbits(mapa == mapa[y, x])
            guardar[f"toque_{chave}"] = np.array([x, y])
        np.savez_compressed(saida / f"{codigo}.npz", **guardar)
        if n % 50 == 0:
            print(n, "fotos", flush=True)


if __name__ == "__main__":
    medir(Path(sys.argv[1]), Path(sys.argv[2]))
