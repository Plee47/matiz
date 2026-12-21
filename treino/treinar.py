"""Treina o modelo de cena: uma rede leve que diz, pixel a pixel, o que é cada coisa da foto.

Parte de uma rede que já sabe ver (treinada em outras fotos) e ensina os grupos do Matiz. Com
--so-o-fim, só as últimas camadas aprendem: é a comparação barata.

    python -m treino.treinar C:/dados-coco/cena C:/dados-coco/cena/modelo.pt
"""

import argparse
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision.models.segmentation import (
    DeepLabV3_MobileNet_V3_Large_Weights,
    LRASPP_MobileNet_V3_Large_Weights,
    deeplabv3_mobilenet_v3_large,
    lraspp_mobilenet_v3_large,
)

from matiz.cena import GRUPOS, SEM_ROTULO
from treino.comum import Fotos

LADO = 384  # o recorte quadrado que a rede vê no treino
MEDIA = np.array([0.485, 0.456, 0.406], np.float32)
DESVIO = np.array([0.229, 0.224, 0.225], np.float32)


def criar(tipo: str = "leve", pronta: bool = True) -> nn.Module:
    """A rede com a saída trocada pelos grupos do Matiz."""
    if tipo == "leve":
        pesos = LRASPP_MobileNet_V3_Large_Weights.DEFAULT if pronta else None
        rede = lraspp_mobilenet_v3_large(weights=pesos, weights_backbone=None)
        rede.classifier.low_classifier = nn.Conv2d(40, len(GRUPOS), 1)
        rede.classifier.high_classifier = nn.Conv2d(128, len(GRUPOS), 1)
    else:
        pesos = DeepLabV3_MobileNet_V3_Large_Weights.DEFAULT if pronta else None
        rede = deeplabv3_mobilenet_v3_large(weights=pesos, weights_backbone=None, aux_loss=None)
        rede.aux_classifier = None
        rede.classifier[4] = nn.Conv2d(256, len(GRUPOS), 1)
    return rede


def entrada(foto: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(((foto / np.float32(255) - MEDIA) / DESVIO).transpose(2, 0, 1))


class Treino(Dataset):
    """Cada foto sai de um jeito a cada vez: outro tamanho, outro pedaço, espelhada, outra luz."""

    def __init__(self, fotos: Fotos, codigos: list[int]) -> None:
        self.fotos, self.codigos = fotos, codigos

    def __len__(self) -> int:
        return len(self.codigos)

    def __getitem__(self, i: int):
        sorte = np.random.default_rng()
        codigo = self.codigos[i]
        foto = Image.fromarray(self.fotos.foto(codigo))
        grupos = Image.fromarray(self.fotos.grupos(codigo))
        escala = sorte.uniform(0.6, 1.5)
        tamanho = (round(foto.width * escala), round(foto.height * escala))
        foto = np.asarray(foto.resize(tamanho, Image.BILINEAR), np.float32)
        grupos = np.asarray(grupos.resize(tamanho, Image.NEAREST))
        if sorte.random() < 0.5:
            foto, grupos = foto[:, ::-1], grupos[:, ::-1]
        foto = np.clip(
            (foto - 128) * sorte.uniform(0.8, 1.2) + 128 * sorte.uniform(0.8, 1.2), 0, 255
        )
        tela = np.zeros((LADO, LADO, 3), np.float32)
        rotulo = np.full((LADO, LADO), SEM_ROTULO, np.uint8)
        altura, largura = grupos.shape
        y = sorte.integers(0, max(1, altura - LADO + 1))
        x = sorte.integers(0, max(1, largura - LADO + 1))
        pedaco = foto[y : y + LADO, x : x + LADO]
        tela[: pedaco.shape[0], : pedaco.shape[1]] = pedaco
        rotulo[: pedaco.shape[0], : pedaco.shape[1]] = grupos[y : y + LADO, x : x + LADO]
        return entrada(tela), torch.from_numpy(rotulo.astype(np.int64))


@torch.no_grad()
def prever(rede: nn.Module, foto: np.ndarray, onde: str) -> np.ndarray:
    """O grupo de cada pixel de uma foto inteira."""
    saida = rede(entrada(foto.astype(np.float32))[None].to(onde))["out"]
    return saida.argmax(1)[0].to(torch.uint8).cpu().numpy()


def acerto(rede: nn.Module, fotos: Fotos, codigos: list[int], onde: str) -> float:
    """A média, entre os grupos, de quanto a área prevista coincide com a marcada (IoU)."""
    rede.eval()
    n = len(GRUPOS)
    contagem = np.zeros((n, n), np.int64)
    for codigo in codigos:
        certo, visto = fotos.grupos(codigo), prever(rede, fotos.foto(codigo), onde)
        vale = certo != SEM_ROTULO
        contagem += np.bincount(n * certo[vale].astype(int) + visto[vale], minlength=n * n).reshape(
            n, n
        )
    juntos = np.diag(contagem)
    todos = contagem.sum(0) + contagem.sum(1) - juntos
    return float((juntos[todos > 0] / todos[todos > 0]).mean())


def treinar(pasta: Path, saida: Path, tipo: str, so_o_fim: bool, epocas: int, lote: int) -> None:
    onde = "cuda" if torch.cuda.is_available() else "cpu"
    fotos = Fotos(pasta)
    dados = DataLoader(
        Treino(fotos, fotos.divisao["treino"]),
        batch_size=lote,
        shuffle=True,
        num_workers=6,
        drop_last=True,
        persistent_workers=True,
    )
    rede = criar(tipo).to(onde)
    if so_o_fim:
        for p in rede.backbone.parameters():
            p.requires_grad = False
    fim = [p for p in rede.classifier.parameters() if p.requires_grad]
    corpo = [p for p in rede.backbone.parameters() if p.requires_grad]
    ajuste = torch.optim.AdamW(
        [{"params": fim, "lr": 2e-3}, {"params": corpo, "lr": 3e-4}], weight_decay=1e-4
    )
    passos = epocas * len(dados)
    ritmo = torch.optim.lr_scheduler.OneCycleLR(
        ajuste, max_lr=[2e-3, 3e-4], total_steps=passos, pct_start=0.05
    )
    perda = nn.CrossEntropyLoss(ignore_index=SEM_ROTULO)
    balanca = torch.amp.GradScaler(enabled=onde == "cuda")
    melhor, inicio = 0.0, time.time()
    for epoca in range(1, epocas + 1):
        rede.train()
        if so_o_fim:
            rede.backbone.eval()
        soma = 0.0
        for x, y in dados:
            x, y = x.to(onde, non_blocking=True), y.to(onde, non_blocking=True)
            with torch.autocast(onde, enabled=onde == "cuda"):
                erro = perda(rede(x)["out"], y)
            ajuste.zero_grad(set_to_none=True)
            balanca.scale(erro).backward()
            balanca.step(ajuste)
            balanca.update()
            ritmo.step()
            soma += erro.item()
        texto = f"época {epoca}: perda {soma / len(dados):.3f}"
        if epoca % 5 == 0 or epoca == epocas:
            nota = acerto(rede, fotos, fotos.divisao["validacao"], onde)
            texto += f", acerto na validação {nota:.3f}"
            if nota > melhor:
                melhor = nota
                torch.save({"tipo": tipo, "pesos": rede.state_dict(), "validacao": nota}, saida)
        print(texto, f"({time.time() - inicio:.0f} s)", flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("pasta", type=Path)
    a.add_argument("saida", type=Path)
    a.add_argument("--tipo", default="leve", choices=["leve", "maior"])
    a.add_argument("--so-o-fim", action="store_true")
    a.add_argument("--epocas", type=int, default=60)
    a.add_argument("--lote", type=int, default=16)
    o = a.parse_args()
    treinar(o.pasta, o.saida, o.tipo, o.so_o_fim, o.epocas, o.lote)
