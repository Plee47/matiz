"""Testa uma versão compacta do modelo de cena, com números de 8 bits no lugar dos de 32.

O arquivo fica menor e a conta mais rápida, mas a rede erra mais. O resultado vai para
dados/avaliacao_compacto.json, e serve para decidir qual das duas vai para o site.

    python -m treino.compactar C:/dados-coco/cena web/cena.onnx
"""

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import CalibrationDataReader, QuantFormat, QuantType, quantize_static
from onnxruntime.quantization.shape_inference import quant_pre_process

from matiz.cena import GRUPOS, SEM_ROTULO
from treino.comum import Fotos

FOTOS = 200  # de teste, para medir
AJUSTE = 150  # de treino, para a rede compacta acertar a escala dos números


def rgba(fotos: Fotos, codigo: int) -> np.ndarray:
    foto = fotos.foto(codigo)
    return np.concatenate([foto, np.full((*foto.shape[:2], 1), 255, np.uint8)], axis=2)[None]


class Exemplos(CalibrationDataReader):
    def __init__(self, fotos: Fotos) -> None:
        self.fotos, self.fila = fotos, iter(fotos.divisao["treino"][:AJUSTE])

    def get_next(self):
        codigo = next(self.fila, None)
        return None if codigo is None else {"rgba": rgba(self.fotos, codigo)}


def medir(arquivo: Path, fotos: Fotos) -> dict:
    """O acerto médio entre os grupos e o tempo por foto, num só núcleo, como no navegador."""
    ajustes = ort.SessionOptions()
    ajustes.intra_op_num_threads = 1
    rede = ort.InferenceSession(arquivo, ajustes, providers=["CPUExecutionProvider"])
    n = len(GRUPOS)
    contagem, tempo = np.zeros((n, n), np.int64), 0.0
    for codigo in fotos.divisao["teste"][:FOTOS]:
        entrada = rgba(fotos, codigo)
        inicio = time.perf_counter()
        visto = rede.run(None, {"rgba": entrada})[0][0]
        tempo += time.perf_counter() - inicio
        certo = fotos.grupos(codigo)
        vale = certo != SEM_ROTULO
        contagem += np.bincount(n * certo[vale].astype(int) + visto[vale], minlength=n * n).reshape(
            n, n
        )
    juntos = np.diag(contagem)
    todos = contagem.sum(0) + contagem.sum(1) - juntos
    return {
        "acerto": round(float((juntos[todos > 0] / todos[todos > 0]).mean()), 3),
        "ms_por_foto": round(1000 * tempo / FOTOS),
        "megabytes": round(arquivo.stat().st_size / 1e6, 1),
    }


def comparar(pasta: Path, inteiro: Path) -> dict:
    fotos = Fotos(pasta)
    with tempfile.TemporaryDirectory() as temporaria:
        pronto, compacto = Path(temporaria) / "pronto.onnx", Path(temporaria) / "compacto.onnx"
        quant_pre_process(inteiro, pronto)
        quantize_static(
            pronto,
            compacto,
            Exemplos(fotos),
            quant_format=QuantFormat.QDQ,
            per_channel=True,
            activation_type=QuantType.QUInt8,
            weight_type=QuantType.QInt8,
        )
        return {
            "fotos": FOTOS,
            "inteiro": medir(inteiro, fotos),
            "compacto": medir(compacto, fotos),
        }


if __name__ == "__main__":
    resultado = comparar(Path(sys.argv[1]), Path(sys.argv[2]))
    destino = Path(__file__).parent.parent / "dados" / "avaliacao_compacto.json"
    destino.write_text(json.dumps(resultado, indent=1) + "\n", encoding="utf-8")
    print(resultado)
