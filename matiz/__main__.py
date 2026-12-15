"""Uso:

python -m matiz analisar dados/catalogo.csv --limite 2 --saida substituicoes.csv
python -m matiz conferir "#3366aa" dados/catalogo.csv
"""

import argparse
import csv
import sys

from .catalogo import lab_de, ler
from .cie import hex_para_rgb
from .deltae import matriz
from .relatorio import analisar, separar, substituicoes
from .triagem import conferir


def _analisar(args) -> None:
    cores = ler(args.catalogo)
    r = analisar(cores, args.limite)
    n = r["medidas"]
    print(f"{r['total']} cores no catálogo, {n} com RGB confiável")
    print(f"  {r['cadastro']['pendentes']} com RGB pendente (0,0,0)")
    print(f"  {len(r['cadastro']['nome_nao_combina'])} com nome que não combina com o RGB")
    print(f"  {r['cadastro']['mesmo_rgb']} dividem o mesmo RGB com outra")
    print(f"Com limite de Delta E 2000 em {args.limite:g}:")
    print(f"  {r['com_irma']} têm ao menos uma irmã ({r['com_irma'] / n:.0%})")
    print(f"  {r['sobram']} sobram ({r['sobram'] / n:.0%}); ficam {r['distintas']}")
    print(f"  as que sobram guardam {r['estoque_nas_que_sobram']:.0%} do estoque")
    print(f"  e fazem {r['vendas_nas_que_sobram']:.0%} das vendas")
    if args.saida:
        medidas, _ = separar(cores)
        linhas = substituicoes(medidas, matriz(lab_de(medidas)), args.limite)
        with open(args.saida, "w", encoding="utf-8-sig", newline="") as arquivo:
            campos = list(linhas[0]) if linhas else ["codigo", "substituta", "delta_e"]
            escritor = csv.DictWriter(arquivo, campos)
            escritor.writeheader()
            escritor.writerows(linhas)
        print(f"Lista de substituições em {args.saida}")


def _conferir(args) -> None:
    medidas, _ = separar(ler(args.catalogo))
    parecer = conferir(hex_para_rgb(args.cor), medidas, lab_de(medidas))
    print(f"{args.cor}: {parecer.decisao}")
    for cor, d in parecer.vizinhas:
        print(f"  {d:5.2f}  {cor.hex}  {cor.codigo}  {cor.nome}")


def principal(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="matiz", description="Encontra cores repetidas.")
    comandos = parser.add_subparsers(required=True)
    a = comandos.add_parser("analisar", help="mede a redundância de um catálogo")
    a.add_argument("catalogo")
    a.add_argument("--limite", type=float, default=2)
    a.add_argument("--saida", help="CSV com cada cor que sobra e a substituta")
    a.set_defaults(funcao=_analisar)
    c = comandos.add_parser("conferir", help="confere uma cor nova contra o catálogo")
    c.add_argument("cor", help="cor no formato #RRGGBB")
    c.add_argument("catalogo")
    c.set_defaults(funcao=_conferir)
    args = parser.parse_args(argumentos)
    try:
        args.funcao(args)
    except (ValueError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(principal())
