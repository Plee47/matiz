"""Gera o catálogo simulado em dados/catalogo.csv. A semente é fixa: sai sempre o mesmo."""

from pathlib import Path

from matiz.catalogo import gravar, simular

if __name__ == "__main__":
    destino = Path(__file__).resolve().parent.parent / "dados" / "catalogo.csv"
    destino.parent.mkdir(exist_ok=True)
    cores = simular()
    gravar(cores, destino)
    print(f"{len(cores)} cores em {destino}")
