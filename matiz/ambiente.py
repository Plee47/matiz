"""A base de cores capturadas, organizada por ambiente: um cômodo, uma visita, uma sessão."""

import csv
import io
import json
from dataclasses import asdict, dataclass, field

import numpy as np

from .cie import hex_para_rgb, rgb_para_lab
from .deltae import delta_e_2000
from .nomes import croma_e_matiz, nomear
from .paleta import Tom

# A avaliação da paleta mostra um erro típico perto de 5 na captura por câmera. Chamar de iguais só
# as cores abaixo de 2, como no catálogo, seria uma precisão que a câmera não tem.
LIMITE_CAMERA = 5.0
CROMA_NEUTRO = 10
COLUNAS = ["codigo", "nome", "hex", "ambiente", "cor", "parte", "L", "a", "b", "quando"]


@dataclass
class Item:
    id: int
    ambiente: str
    nome: str
    tons: list[Tom]
    quando: str = ""
    imagem: str = ""
    ideia: str = ""  # a cor que a pessoa quer pôr no lugar, se experimentou alguma
    ideia_tom: int = 0  # qual dos tons ela trocaria

    @property
    def principal(self) -> Tom:
        return self.tons[0]


@dataclass
class Base:
    itens: list[Item] = field(default_factory=list)

    def guardar(
        self,
        ambiente: str,
        nome: str,
        tons: list[Tom],
        quando: str = "",
        imagem: str = "",
        ideia: str = "",
        ideia_tom: int = 0,
    ) -> Item:
        ambiente = " ".join(ambiente.split())
        if not ambiente:
            raise ValueError("diga em que ambiente guardar")
        if not tons:
            raise ValueError("não há cor para guardar")
        # "sala" e "Sala" são o mesmo lugar: vale a forma escrita primeiro.
        for existente in self.ambientes():
            if existente.casefold() == ambiente.casefold():
                ambiente = existente
        novo = max((i.id for i in self.itens), default=0) + 1
        nome = " ".join(nome.split()) or nomear(hex_para_rgb(tons[0].hex)).capitalize()
        item = Item(novo, ambiente, nome, list(tons), quando, imagem, ideia, ideia_tom)
        self.itens.append(item)
        return item

    def apagar(self, numero: int) -> None:
        self.itens = [i for i in self.itens if i.id != numero]

    def ambientes(self) -> list[str]:
        return list(dict.fromkeys(i.ambiente for i in self.itens))

    def de(self, ambiente: str) -> list[Item]:
        return [i for i in self.itens if i.ambiente == ambiente]

    def parecidas(self, cor: str, limite: float = LIMITE_CAMERA) -> list[tuple[Item, float]]:
        """Itens já guardados cuja cor principal está perto desta, do mais perto ao mais longe."""
        if not self.itens:
            return []
        d = delta_e_2000(_lab([cor]), _lab([i.principal.hex for i in self.itens]))
        return [(self.itens[j], float(d[j])) for j in np.argsort(d) if d[j] < limite]

    def para_json(self) -> str:
        return json.dumps([asdict(i) for i in self.itens], ensure_ascii=False)

    @classmethod
    def de_json(cls, texto: str) -> "Base":
        itens = []
        for dados in json.loads(texto):
            tons = [Tom(**t) for t in dados.pop("tons")]
            for tom in tons:
                hex_para_rgb(tom.hex)
            itens.append(Item(tons=tons, **dados))
        return cls(itens)

    def para_csv(self) -> str:
        """Uma linha por cor. As colunas codigo, nome e hex são as que `matiz analisar` lê."""
        saida = io.StringIO()
        escritor = csv.writer(saida, lineterminator="\n")
        escritor.writerow(
            ["codigo", "nome", "hex", "ambiente", "cor", "parte", "L", "a", "b", "quando"]
        )
        for i in self.itens:
            for n, tom in enumerate(i.tons, start=1):
                rgb = hex_para_rgb(tom.hex)
                lab = [f"{v:.1f}" for v in rgb_para_lab(rgb)]
                linha = [f"{i.id}-{n}", i.nome, tom.hex, i.ambiente, nomear(rgb), tom.parte]
                escritor.writerow([*linha, *lab, i.quando])
        return saida.getvalue()


def _lab(cores: list[str]) -> np.ndarray:
    return rgb_para_lab(np.array([hex_para_rgb(c) for c in cores]))


def temperatura(lab) -> str:
    croma, matiz = croma_e_matiz(lab)
    if croma < CROMA_NEUTRO:
        return "neutras"
    return "quentes" if matiz < 110 or matiz >= 330 else "frias"


def resumir(itens: list[Item]) -> dict:
    """Retrato de um ambiente. Cada item pesa igual: a câmera não sabe o tamanho das coisas."""
    if not itens:
        raise ValueError("ambiente sem cores")
    tons = [(t.hex, t.parte / len(itens)) for i in itens for t in i.tons]
    lab = _lab([t[0] for t in tons])
    partes = {"quentes": 0.0, "frias": 0.0, "neutras": 0.0}
    for cor, (_, parte) in zip(lab, tons, strict=True):
        partes[temperatura(cor)] += parte
    pares = []
    for n, item in enumerate(itens):
        for outro in itens[n + 1 :]:
            d = float(delta_e_2000(*_lab([item.principal.hex, outro.principal.hex])))
            if d < LIMITE_CAMERA:
                pares.append((item, outro, d))
    return {
        "tons": sorted(tons, key=lambda t: -t[1]),
        "partes": partes,
        "luminosidade": float(sum(c[0] * t[1] for c, t in zip(lab, tons, strict=True))),
        "pares": sorted(pares, key=lambda p: p[2]),
    }
