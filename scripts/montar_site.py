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
from matiz.limiar import RODADAS
from matiz.relatorio import analisar, curvas

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "_site"
CATALOGO = RAIZ / "dados" / "catalogo.csv"
# Não entram na primeira visita: o modelo de cena só é baixado por quem lê um ambiente.
DEPOIS = {"sw.js", "cena.onnx"}
PINTURAS = {
    "chapada": "Cor chapada",
    "proporcao": "Proporção no RGB",
    "soma_no_lab": "Soma no CIELAB",
    "dicromatico": "Cor e brilho separados",
}
CENAS = {
    "posicao": "Grupo mais comum em cada posição",
    "camera": "Câmera de antes",
    "so-o-fim": "Só o fim da rede treinado",
    "leve": "Rede leve inteira",
    "maior": "Rede maior inteira",
}


def inteiro(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def decimal(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def ler_avaliacao(nome: str) -> dict:
    return json.loads((RAIZ / "dados" / f"avaliacao_{nome}.json").read_text(encoding="utf-8"))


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
        "distintas": inteiro(r["distintas"]),
        "estoque": f"{r['estoque_nas_que_sobram']:.0%}",
        "vendas": f"{r['vendas_nas_que_sobram']:.0%}",
        "fora": inteiro(r["total"] - r["medidas"]),
        "pendentes": inteiro(r["cadastro"]["pendentes"]),
        "n_trocadas": str(len(estranhas)),
        "plantadas": str(len(plantadas)),
        "achadas": str(len(achadas)),
        "trocadas": "".join(
            f'<li class="amostra"><i style="background:{x["hex"]}"></i>'
            f"<span>{escape(x['nome'])}</span></li>"
            for x in estranhas[:14]
        ),
        "cadeia": inteiro(r["cadeia"]["cores"]),
        "cadeia_max": f"{r['cadeia']['maior_diferenca']:.1f}".replace(".", ","),
        "f76_pares": inteiro(formula_76["pares"]),
        "f76_achados": inteiro(formula_76["achados"]),
        "f76_a_mais": inteiro(formula_76["a_mais"]),
    }


def textos_da_paleta(avaliacao: dict) -> dict[str, str]:
    quente, metodos = avaliacao["luzes"]["lampada_quente"], avaliacao["metodos"]
    return {
        "cenas": inteiro(avaliacao["cenas"]),
        "quente_sem": decimal(quente["sem_folha"]),
        "quente_com": decimal(quente["com_folha"]),
        "quantidade": f"{metodos['paleta']['quantidade_certa']:.0%}",
        "quatro_fixos": f"{metodos['quatro_fixos']['quantidade_certa']:.0%}",
    }


def textos_do_teste(avaliacao: dict) -> dict[str, str]:
    adaptativo, fixo = (avaliacao[m]["erro"] for m in ("adaptativo", "fixo"))
    if adaptativo[RODADAS - 1] >= fixo[-1]:
        raise ValueError("a página diz que o teste adaptativo ganha, e agora não: reveja o texto")
    return {
        "pessoas": inteiro(avaliacao["pessoas"]),
        "rodadas": str(RODADAS),
        "erro_adaptativo": f"{adaptativo[RODADAS - 1]:.0%}",
        "erro_fixo_24": f"{fixo[-1]:.0%}",
    }


def textos_da_pintura(avaliacao: dict) -> dict[str, str]:
    metodos = avaliacao["metodos"]
    for origem in ("claro", "escuro"):
        if min(PINTURAS, key=lambda m: metodos[m][origem]) != "dicromatico":
            raise ValueError("a página diz que a pintura escolhida ganha, e agora não: reveja")
    ordem = sorted(PINTURAS, key=lambda m: metodos[m]["claro"])
    return {
        "cenas_pintura": inteiro(avaliacao["cenas"]),
        "ruido": decimal(metodos["so_ruido"]["claro"]),
        "barras_pintura": "".join(
            f"<li{' class="meu-metodo"' if m == 'dicromatico' else ''}>{PINTURAS[m]}"
            f'<div style="--v:{metodos[m]["claro"]:.2f}">{decimal(metodos[m]["claro"])}</div></li>'
            for m in ordem
        ),
        "escuro_nosso": decimal(metodos["dicromatico"]["escuro"]),
        "escuro_segundo": decimal(sorted(metodos[m]["escuro"] for m in PINTURAS)[1]),
    }


def textos_da_cena(avaliacao: dict) -> dict[str, str]:
    camera, modelos = avaliacao["camera"], avaliacao["modelos"]
    nosso = modelos["leve"]
    areas = {"camera": camera["area_com_nome"]} | {
        m: v["area_com_nome"] for m, v in modelos.items()
    }
    cor = {m: v["superficies"]["cor"]["mediana"] for m, v in (("camera", camera), ("leve", nosso))}
    if areas["leve"] <= max(areas["camera"], areas["posicao"]) or cor["leve"] >= cor["camera"]:
        raise ValueError("a página diz que o modelo de cena ganha da câmera de antes, e agora não")
    return {
        "fotos_cena": inteiro(avaliacao["fotos"]["teste"]),
        "fotos_treino": inteiro(avaliacao["fotos"]["treino"]),
        "barras_cena": "".join(
            f"<li{' class="meu-metodo"' if m == 'leve' else ''}>{CENAS[m]}"
            f'<div style="--v:{100 * areas[m]:.1f}">{areas[m]:.0%}</div></li>'
            for m in sorted(CENAS, key=areas.get)
        ),
        "cena_area": f"{areas['leve']:.0%}",
        "camera_area": f"{areas['camera']:.0%}",
        "cena_coincide": f"{nosso['superficies']['coincide']['mediana']:.0%}",
        "toque_coincide": f"{camera['superficies']['coincide']['mediana']:.0%}",
        "cena_cor": decimal(cor["leve"]),
        "toque_cor": decimal(cor["camera"]),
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

    paleta, teste = textos_da_paleta(ler_avaliacao("paleta")), ler_avaliacao("teste")
    valores = textos(cores, resultado, dados.pop("formula_76")) | paleta | textos_do_teste(teste)
    cena = textos_da_cena(ler_avaliacao("cena"))
    preencher(saida / "index.html", valores | textos_da_pintura(ler_avaliacao("pintura")) | cena)
    preencher(saida / "camera.html", paleta | cena)
    dados["teste"] = {m: teste[m]["erro"] for m in ("adaptativo", "fixo")}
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
    site = sorted(p.relative_to(saida).as_posix() for p in saida.rglob("*") if p.is_file())
    (saida / "guardar.json").write_text(
        json.dumps([p for p in site if p not in DEPOIS], indent=1), encoding="utf-8"
    )
    return arquivos


if __name__ == "__main__":
    print(f"{len(montar())} arquivos para o navegador em {SAIDA}")
