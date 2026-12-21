"""Empacota a rede treinada num arquivo que o navegador sabe rodar (ONNX).

O arquivo recebe a foto como o navegador a entrega (pixels RGBA, de 0 a 255) e devolve o grupo de
cada pixel e a certeza da rede naquele pixel, de 0 a 255.

    python -m treino.exportar C:/dados-coco/cena/leve.pt web/cena.onnx
"""

import sys
from pathlib import Path

import torch
from torch import nn

from treino.treinar import DESVIO, MEDIA, criar


class ParaONavegador(nn.Module):
    def __init__(self, rede: nn.Module) -> None:
        super().__init__()
        self.rede = rede
        self.register_buffer("media", torch.tensor(MEDIA * 255).view(1, 3, 1, 1))
        self.register_buffer("desvio", torch.tensor(DESVIO * 255).view(1, 3, 1, 1))

    def forward(self, rgba: torch.Tensor):
        x = rgba[..., :3].permute(0, 3, 1, 2).float()
        chances = self.rede((x - self.media) / self.desvio)["out"].softmax(1)
        certeza, grupo = chances.max(1)
        return grupo.to(torch.uint8), (certeza * 255).to(torch.uint8)


def exportar(pesos: Path, saida: Path) -> None:
    guardado = torch.load(pesos, map_location="cpu")
    rede = criar(guardado["tipo"], pronta=False)
    rede.load_state_dict(guardado["pesos"])
    exemplo = torch.zeros(1, 384, 512, 4, dtype=torch.uint8)
    torch.onnx.export(
        ParaONavegador(rede).eval(),
        exemplo,
        saida,
        input_names=["rgba"],
        output_names=["grupo", "certeza"],
        dynamic_axes={"rgba": {1: "altura", 2: "largura"}},
        opset_version=17,
        dynamo=False,
    )


if __name__ == "__main__":
    exportar(Path(sys.argv[1]), Path(sys.argv[2]))
