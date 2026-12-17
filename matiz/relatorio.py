"""Junta as análises num resultado só, para o terminal e para a página."""

import numpy as np

from .cadastro import mesmo_rgb, nome_nao_combina, pendentes
from .catalogo import Cor, lab_de
from .deltae import delta_e_76, matriz
from .redundancia import acumulo, distancia_da_irma, em_cadeia, representantes, resumir

LIMITES = [round(0.5 + 0.25 * i, 2) for i in range(19)]  # 0,5 a 5


def separar(cores: list[Cor]) -> tuple[list[Cor], dict]:
    """Tira da medição as cores cujo RGB não é confiável."""
    vazias, estranhas = pendentes(cores), nome_nao_combina(cores)
    fora = set(vazias) | set(estranhas)
    cadastro = {
        "pendentes": len(vazias),
        "nome_nao_combina": [
            {"codigo": cores[i].codigo, "nome": cores[i].nome, "hex": cores[i].hex}
            for i in estranhas
        ],
        "mesmo_rgb": sum(len(g) for g in mesmo_rgb(cores)),
    }
    return [c for i, c in enumerate(cores) if i not in fora], cadastro


def por_vendas(cores: list[Cor]) -> np.ndarray:
    """Quem vende mais escolhe primeiro, então fica no lugar das parecidas."""
    return np.argsort([-c.vendas for c in cores], kind="stable")


def substituicoes(cores: list[Cor], distancias: np.ndarray, limite: float) -> list[dict]:
    """A lista de trabalho: cada cor que sobra e quem fica no lugar dela."""
    destino = representantes(distancias, limite, por_vendas(cores))
    linhas = [
        {
            "codigo": cores[i].codigo,
            "nome": cores[i].nome,
            "hex": cores[i].hex,
            "substituta": cores[j].codigo,
            "nome_substituta": cores[j].nome,
            "hex_substituta": cores[j].hex,
            "delta_e": round(float(distancias[i, j]), 2),
            "vendas": cores[i].vendas,
            "estoque": cores[i].estoque,
        }
        for i, j in enumerate(destino)
        if i != j
    ]
    return sorted(linhas, key=lambda x: -x["estoque"])


def parte(valor: float, total: float) -> float:
    return valor / total if total else 0.0


def analisar(cores: list[Cor], limite: float = 2) -> dict:
    medidas, cadastro = separar(cores)
    if len(medidas) < 2:
        raise ValueError("o catálogo precisa de pelo menos duas cores com RGB válido")
    d = matriz(lab_de(medidas))
    resumo = resumir(d, limite, por_vendas(medidas))
    saem = substituicoes(medidas, d, limite)
    grupos = em_cadeia(d, limite)
    maior = grupos == np.bincount(grupos).argmax()
    return {
        "total": len(cores),
        "medidas": len(medidas),
        "cadastro": cadastro,
        "limite": limite,
        "com_irma": resumo.com_irma,
        "sobram": resumo.sobram,
        "distintas": resumo.distintas,
        "estoque_nas_que_sobram": parte(
            sum(s["estoque"] for s in saem), sum(c.estoque for c in medidas)
        ),
        "vendas_nas_que_sobram": parte(
            sum(s["vendas"] for s in saem), sum(c.vendas for c in medidas)
        ),
        "sem_venda": sum(c.vendas == 0 for c in medidas),
        "cadeia": {
            "cores": int(maior.sum()),
            "maior_diferenca": float(d[np.ix_(maior, maior)].max()),
        },
    }


def fusoes(cores: list[Cor], distancias: np.ndarray, passo: float = 0.1, ate: float = 6) -> list:
    """Para cada cor, as mudanças de substituta conforme o limite sobe: pares [degrau, substituta].

    No degrau 0 cada cor representa a si mesma. Guardar só as mudanças deixa o arquivo pequeno.
    """
    ordem = por_vendas(cores)
    antes = np.arange(len(cores))
    mudancas: list[list] = [[] for _ in cores]
    for degrau in range(1, round(ate / passo) + 1):
        agora = representantes(distancias, degrau * passo, ordem)
        for i in np.flatnonzero(agora != antes):
            mudancas[i].append([degrau, int(agora[i])])
        antes = agora
    return mudancas


def curvas(cores: list[Cor], limite: float = 2, passo: float = 0.1) -> dict:
    """Os dados dos gráficos e do espaço de cores da página."""
    medidas, _ = separar(cores)
    lab = lab_de(medidas)
    d = matriz(lab)
    ordem = por_vendas(medidas)
    irma = distancia_da_irma(d)
    pares = np.triu_indices(len(medidas), 1)
    iguais, iguais_76 = d[pares] < limite, matriz(lab, delta_e_76)[pares] < limite
    return {
        "limites": LIMITES,
        "com_irma": [int((irma < x).sum()) for x in LIMITES],
        "sobram": [resumir(d, x, ordem).sobram for x in LIMITES],
        "acumulo": acumulo(d, limite).tolist(),
        "espaco": {
            "passo": passo,
            "cores": [
                [c.codigo, c.nome, c.hex, *(round(float(v), 1) for v in p)]
                for c, p in zip(medidas, lab, strict=True)
            ],
            "mudancas": fusoes(medidas, d, passo),
        },
        "formula_76": {
            "pares": int(iguais.sum()),
            "achados": int((iguais & iguais_76).sum()),
            "a_mais": int((iguais_76 & ~iguais).sum()),
        },
    }
