"""Monta o site estático em _site/.

Os números do texto e dos gráficos saem da análise do catálogo na hora de montar: a página não tem
nenhum resultado escrito à mão.

    python scripts/montar_site.py
"""

import json
import re
import shutil
from html import escape
from pathlib import Path

from matiz.catalogo import Cor, ler
from matiz.relatorio import analisar, curvas

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "_site"
CATALOGO = RAIZ / "dados" / "catalogo.csv"
AVALIACAO = RAIZ / "dados" / "avaliacao_paleta.json"


def inteiro(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def textos(cores: list[Cor], r: dict, formula_76: dict) -> dict[str, str]:
    estranhas = r["cadastro"]["nome_nao_combina"]
    plantadas = {c.codigo for c in cores if c.erro == "trocado"}
    achadas = {x["codigo"] for x in estranhas}
    if achadas - plantadas:
        raise ValueError("a página diz que não há alarme falso, e agora há: reveja o texto")
    return {
        "total": inteiro(r["total"]),
        "medidas": inteiro(r["medidas"]),
        "com_irma_pct": f"{r['com_irma'] / r['medidas']:.0%}",
        "sobram_pct": f"{r['sobram'] / r['medidas']:.0%}",
        "sobram": inteiro(r["sobram"]),
        "estoque": f"{r['estoque_nas_que_sobram']:.0%}",
        "vendas": f"{r['vendas_nas_que_sobram']:.0%}",
        "fora": inteiro(r["total"] - r["medidas"]),
        "pendentes": inteiro(r["cadastro"]["pendentes"]),
        "n_trocadas": str(len(estranhas)),
        "plantadas": str(len(plantadas)),
        "achadas": str(len(achadas)),
        "trocadas": "".join(
            f'<li><i style="background:{x["hex"]}"></i>{escape(x["nome"])}</li>'
            for x in estranhas[:14]
        ),
        "cadeia": inteiro(r["cadeia"]["cores"]),
        "cadeia_max": f"{r['cadeia']['maior_diferenca']:.1f}".replace(".", ","),
        "f76_pares": inteiro(formula_76["pares"]),
        "f76_achados": inteiro(formula_76["achados"]),
        "f76_a_mais": inteiro(formula_76["a_mais"]),
    }


def textos_da_camera(avaliacao: dict) -> dict[str, str]:
    quente = avaliacao["luzes"]["lampada_quente"]
    return {
        "cenas": inteiro(avaliacao["cenas"]),
        "quente_sem": f"{quente['sem_folha']:.1f}".replace(".", ","),
        "quente_com": f"{quente['com_folha']:.1f}".replace(".", ","),
        "quantidade": f"{avaliacao['metodos']['paleta']['quantidade_certa']:.0%}",
    }


def preencher(pagina: Path, valores: dict[str, str]) -> None:
    """Uma chave sem valor quebra a montagem em vez de aparecer na página."""
    texto = pagina.read_text(encoding="utf-8")
    texto = re.sub(r"\{\{(\w+)\}\}", lambda m: valores[m[1]], texto)
    pagina.write_text(texto, encoding="utf-8", newline="\n")


def montar(saida: Path = SAIDA) -> list[str]:
    cores = ler(CATALOGO)
    resultado, dados = analisar(cores), curvas(cores)
    if saida.exists():
        shutil.rmtree(saida)
    shutil.copytree(RAIZ / "web", saida, ignore=shutil.ignore_patterns("__pycache__"))

    preencher(saida / "index.html", textos(cores, resultado, dados["formula_76"]))
    avaliacao = json.loads(AVALIACAO.read_text(encoding="utf-8"))
    preencher(saida / "camera.html", textos_da_camera(avaliacao))
    (saida / "dados.json").write_text(
        json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    arquivos = [a.relative_to(RAIZ).as_posix() for a in sorted((RAIZ / "matiz").glob("*.py"))]
    (saida / "matiz").mkdir()
    for relativo in arquivos:
        shutil.copyfile(RAIZ / relativo, saida / relativo)
    shutil.copyfile(CATALOGO, saida / "catalogo.csv")
    arquivos += ["catalogo.csv", *sorted(p.name for p in (RAIZ / "web").glob("*.py"))]
    (saida / "arquivos.json").write_text(json.dumps(arquivos, indent=1), encoding="utf-8")
    return arquivos


if __name__ == "__main__":
    print(f"{len(montar())} arquivos para o navegador em {SAIDA}")
