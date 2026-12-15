"""O catálogo de cores: leitura de CSV e um catálogo simulado para demonstração.

O simulado imita um catálogo que cresce por pedidos: às vezes chega uma cor nova, às vezes uma
variação de outra que já existia, e ninguém confere antes de cadastrar. Como as variações e os
erros são plantados, dá para conferir se a análise os encontra. Nomes, códigos e quantidades são
sorteados e não representam nenhuma empresa.
"""

import csv
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import numpy as np

from .cie import hex_para_rgb, lab_para_rgb, rgb_para_hex, rgb_para_lab
from .deltae import delta_e_2000

FAMILIAS = {
    # nome: (matiz em graus, espalhamento, croma média, luminosidade média, peso)
    "Vermelho": (30, 9, 58, 44, 10),
    "Laranja": (58, 7, 60, 64, 6),
    "Amarelo": (90, 7, 62, 82, 7),
    "Verde": (148, 18, 34, 54, 14),
    "Azul": (266, 14, 34, 45, 22),
    "Roxo": (312, 9, 34, 42, 7),
    "Rosa": (356, 12, 34, 68, 12),
    "Cinza": (250, 90, 3, 58, 13),
    "Branco": (95, 60, 2, 95, 5),
    "Preto": (270, 90, 2, 12, 4),
}
APELIDOS = [
    "Alvorada",
    "Brisa",
    "Cais",
    "Duna",
    "Farol",
    "Geada",
    "Horta",
    "Ilha",
    "Jardim",
    "Lagoa",
    "Maré",
    "Neblina",
    "Orvalho",
    "Pedra",
    "Quintal",
    "Ribeira",
    "Serra",
    "Trilha",
    "Varanda",
    "Vento",
    "Areia",
    "Campo",
    "Fogueira",
    "Mirante",
    "Porto",
    "Relva",
    "Sereno",
    "Telha",
    "Vila",
    "Zênite",
]


@dataclass
class Cor:
    codigo: str
    nome: str
    hex: str
    vendas: int = 0
    estoque: int = 0
    origem: str = ""  # só no simulado: código da cor que esta repete
    erro: str = ""  # só no simulado: "pendente" ou "trocado"

    @property
    def rgb(self) -> np.ndarray:
        return hex_para_rgb(self.hex)


def lab_de(cores: list[Cor]) -> np.ndarray:
    return rgb_para_lab(np.array([c.rgb for c in cores]).reshape(-1, 3))


def ler(caminho: str | Path) -> list[Cor]:
    """Lê um CSV com as colunas codigo, nome e hex; vendas e estoque são opcionais."""
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        faltam = {"codigo", "nome", "hex"} - set(leitor.fieldnames or [])
        if faltam:
            raise ValueError(f"faltam colunas no CSV: {', '.join(sorted(faltam))}")
        cores = []
        for n, linha in enumerate(leitor, start=2):
            try:
                cor = Cor(
                    codigo=linha["codigo"],
                    nome=linha["nome"],
                    hex=rgb_para_hex(hex_para_rgb(linha["hex"])),
                    vendas=int(linha.get("vendas") or 0),
                    estoque=int(linha.get("estoque") or 0),
                    origem=linha.get("origem") or "",
                    erro=linha.get("erro") or "",
                )
            except ValueError as e:
                raise ValueError(f"linha {n}: {e}") from e
            cores.append(cor)
    return cores


def gravar(cores: list[Cor], caminho: str | Path) -> None:
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, [f.name for f in fields(Cor)], lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(asdict(c) for c in cores)


def variar(lab, alvo: float, sorte: np.random.Generator) -> np.ndarray:
    """Um RGB a cerca de `alvo` de CIEDE2000 da cor dada, numa direção sorteada."""
    lab = np.asarray(lab, float)
    for _ in range(50):
        direcao = sorte.normal(size=3)
        passo = direcao / np.linalg.norm(direcao) * alvo
        for _ in range(4):
            passo *= alvo / max(float(delta_e_2000(lab, lab + passo)), 1e-6)
        rgb, cabe = lab_para_rgb(lab + passo)
        if cabe:
            return rgb
    return rgb


def _cor_nova(familia: str, sorte: np.random.Generator) -> np.ndarray:
    matiz, espalha, croma, luz, _ = FAMILIAS[familia]
    neutra = croma < 10
    while True:
        h = np.radians(sorte.normal(matiz, espalha))
        c = abs(sorte.normal(croma, croma * 0.35))
        luminosidade = sorte.normal(luz, 3 if neutra and familia != "Cinza" else 14)
        lab = [luminosidade, c * np.cos(h), c * np.sin(h)]
        rgb, cabe = lab_para_rgb(lab)
        if cabe and 0 < luminosidade < 100:
            return rgb


def simular(
    quantidade: int = 2400,
    repetidas: float = 0.30,
    pendentes: float = 0.05,
    trocados: float = 0.01,
    semente: int = 11664,
) -> list[Cor]:
    sorte = np.random.default_rng(semente)
    nomes = list(FAMILIAS)
    pesos = np.array([FAMILIAS[n][4] for n in nomes], float)
    pesos /= pesos.sum()

    cores: list[Cor] = []
    for i in range(quantidade):
        codigo, origem = f"M{i + 1:04d}", ""
        if cores and sorte.random() < repetidas:
            mae = cores[sorte.integers(len(cores))]
            familia, origem = mae.nome.split()[0], mae.codigo
            # A maioria das variações é pequena; algumas são o mesmo RGB com outro nome.
            alvo = 0 if sorte.random() < 0.1 else sorte.gamma(3, 0.5)
            rgb = variar(rgb_para_lab(mae.rgb), alvo, sorte) if alvo else mae.rgb
        else:
            familia = nomes[sorte.choice(len(nomes), p=pesos)]
            rgb = _cor_nova(familia, sorte)
        nome = f"{familia} {sorte.choice(APELIDOS)} {sorte.integers(10, 100)}"
        cores.append(Cor(codigo, nome, rgb_para_hex(rgb), origem=origem))

    # Poucas cores vendem muito e boa parte não vende nada; o estoque acompanha só em parte.
    ordem = sorte.permutation(quantidade)
    vendas = np.where(
        sorte.random(quantidade) < 0.35, 0, 60_000 / (ordem + 1) ** 1.05 * sorte.lognormal(0, 0.4)
    )
    estoque = sorte.lognormal(3.2, 1.1, quantidade) + 0.05 * vendas
    for cor, v, e in zip(cores, vendas, estoque, strict=True):
        cor.vendas, cor.estoque = int(v), int(e)

    # Erros de cadastro entram no fim, para não contaminar as variações.
    sorteadas = sorte.permutation(quantidade)
    n_pendentes, n_trocados = int(quantidade * pendentes), int(quantidade * trocados)
    for i in sorteadas[:n_pendentes]:
        cores[i].hex, cores[i].erro = "#000000", "pendente"
    coloridas = [i for i in sorteadas[n_pendentes:] if np.ptp(cores[i].rgb) > 90]
    for i in coloridas[:n_trocados]:
        cores[i].hex, cores[i].erro = rgb_para_hex(cores[i].rgb[::-1]), "trocado"
    return cores
