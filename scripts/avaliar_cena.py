"""Mede, em fotos reais marcadas à mão, o que a câmera reconhece e o quanto o recorte muda a cor.

Usa as 500 fotos de teste do COCO, que nenhum dos modelos viu no treino. As fotos, os recortes da
câmera e os mapas previstos são preparados antes, pelos módulos de treino/. O resultado vai para
dados/avaliacao_cena.json.

    python scripts/avaliar_cena.py C:/dados-coco/cena
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from matiz.cena import GRUPOS, SEM_ROTULO
from matiz.cie import hex_para_rgb, rgb_para_lab
from matiz.deltae import delta_e_2000
from matiz.paleta import Tom, extrair
from treino.comum import SUPERFICIES, Fotos, para_medir

PESSOA = GRUPOS.index("Pessoa")
MODELOS = {"posicao": "O grupo mais comum em cada posição", "so-o-fim": "Só o fim da rede treinado"}
MODELOS |= {"leve": "Rede leve inteira", "maior": "Rede maior inteira"}


def erro_de_cor(certos: list[Tom], medidos: list[Tom]) -> float:
    """Quanto as cores medidas se afastam das certas: cada cor certa procura a medida mais perto.

    A média leva em conta a parte que cada cor certa ocupa.
    """
    a = rgb_para_lab(np.array([hex_para_rgb(t.hex) for t in certos]))
    b = rgb_para_lab(np.array([hex_para_rgb(t.hex) for t in medidos]))
    perto = delta_e_2000(a[:, None], b[None]).min(axis=1)
    return float(perto @ [t.parte for t in certos])


def coincide(a: np.ndarray, b: np.ndarray) -> float:
    """A área em comum dividida pela área somada (IoU)."""
    junto = (a | b).sum()
    return float((a & b).sum() / junto) if junto else 0.0


def moldura(mascara: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.nonzero(mascara)
    return xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1


def dentro_da(caixa, formato) -> np.ndarray:
    x, y, w, h = (int(round(v)) for v in caixa)
    area = np.zeros(formato, bool)
    area[max(0, y) : y + h, max(0, x) : x + w] = True
    return area


def caixas_iguais(a, b) -> float:
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / (a[2] * a[3] + b[2] * b[3] - x * y)


def resumo(valores: list[float]) -> dict:
    v = np.array(valores)
    return {
        "n": len(v),
        "mediana": round(float(np.median(v)), 2),
        "p90": round(float(np.quantile(v, 0.9)), 2),
    }


def camera(fotos: Fotos) -> dict:
    """A câmera de hoje: o reconhecimento de 80 tipos de objeto e o recorte pelo toque."""
    area = {"marcada": 0, "objetos": 0, "achada": 0}
    objetos = {"n": 0, "achados": 0, "coincide": [], "cor": [], "retangulo": [], "ruido": []}
    superficies = {g: {"coincide": [], "cor": []} for g in SUPERFICIES}
    for codigo in fotos.divisao["teste"]:
        foto, grupos, partes = fotos.foto(codigo), fotos.grupos(codigo), fotos.partes(codigo)
        visto = np.load(fotos.pasta / "camera" / f"{codigo}.npz")
        caixas, nomes = visto["caixas"], visto["nomes"]
        area["marcada"] += int(((grupos != SEM_ROTULO) & (grupos != PESSOA)).sum())

        def achado(categoria, mascara, caixas=caixas, nomes=nomes):
            m = moldura(mascara)
            iguais = [c for c, n in zip(caixas, nomes, strict=True) if n == categoria]
            return next((c for c in iguais if caixas_iguais(m, c) >= 0.5), None)

        for d in fotos.de(codigo):
            if d["objeto"] and d["categoria"] != "person":
                mascara = partes == d["parte"]
                if not mascara.any():
                    continue
                area["objetos"] += int(mascara.sum())
                if achado(d["categoria"], mascara) is not None:
                    area["achada"] += int(mascara.sum())

        for chave, categoria, mascara in para_medir(fotos, codigo):
            certos = extrair(foto[mascara])
            x, y = visto[f"toque_{chave}"]
            recorte = np.unpackbits(visto[chave])[: mascara.size].reshape(mascara.shape) > 0
            # Como no site: com um objeto reconhecido debaixo do dedo, vale o menor, e o recorte
            # não sai da marca dele.
            em_volta = [c for c in caixas if c[0] <= x <= c[0] + c[2] and c[1] <= y <= c[1] + c[3]]
            if em_volta:
                recorte &= dentro_da(min(em_volta, key=lambda c: c[2] * c[3]), mascara.shape)
            medidos = extrair(foto[recorte]) if recorte.sum() >= 60 else []
            if chave.startswith("grupo"):
                onde = superficies[int(chave[5:])]
                onde["coincide"].append(coincide(mascara, recorte))
                if medidos:
                    onde["cor"].append(erro_de_cor(certos, medidos))
                continue
            objetos["n"] += 1
            objetos["coincide"].append(coincide(mascara, recorte))
            objetos["ruido"].append(erro_de_cor(certos, extrair(foto[mascara], semente=1)))
            if medidos:
                objetos["cor"].append(erro_de_cor(certos, medidos))
            caixa = achado(categoria, mascara)
            if caixa is not None:
                objetos["achados"] += 1
                marca = dentro_da(caixa, mascara.shape)
                objetos["retangulo"].append(erro_de_cor(certos, extrair(foto[marca])))
    todas = {k: sum((s[k] for s in superficies.values()), []) for k in ("coincide", "cor")}
    return {
        "area_com_nome": round(area["achada"] / area["marcada"], 3),
        "area_de_objetos": round(area["objetos"] / area["marcada"], 3),
        "objetos": {
            "n": objetos["n"],
            "reconhecidos": round(objetos["achados"] / objetos["n"], 3),
            "coincide": resumo(objetos["coincide"]),
            "cor": resumo(objetos["cor"]),
            "cor_no_retangulo": resumo(objetos["retangulo"]),
            "ruido": resumo(objetos["ruido"]),
        },
        "superficies": {
            "coincide": resumo(todas["coincide"]),
            "cor": resumo(todas["cor"]),
            "por_grupo": {
                GRUPOS[g]: {"coincide": resumo(s["coincide"]), "cor": resumo(s["cor"])}
                for g, s in superficies.items()
                if len(s["cor"]) >= 15
            },
        },
    }


def modelo(fotos: Fotos, nome: str) -> dict:
    """Um modelo de cena: o acerto por grupo e a cor das superfícies que ele separa."""
    n = len(GRUPOS)
    contagem = np.zeros((n, n), np.int64)
    superficies = {g: {"coincide": [], "cor": []} for g in SUPERFICIES}
    certa = marcada = 0
    for codigo in fotos.divisao["teste"]:
        foto, grupos = fotos.foto(codigo), fotos.grupos(codigo)
        visto = np.asarray(Image.open(fotos.pasta / "previsto" / nome / f"{codigo}.png"))
        vale = grupos != SEM_ROTULO
        contagem += np.bincount(
            n * grupos[vale].astype(int) + visto[vale], minlength=n * n
        ).reshape(n, n)
        conta = vale & (grupos != PESSOA)
        marcada += int(conta.sum())
        certa += int((conta & (visto == grupos) & (grupos != 0)).sum())
        for chave, _, mascara in para_medir(fotos, codigo):
            if not chave.startswith("grupo"):
                continue
            g = int(chave[5:])
            recorte = visto == g
            superficies[g]["coincide"].append(coincide(mascara, recorte))
            if recorte.sum() >= 60:
                superficies[g]["cor"].append(
                    erro_de_cor(extrair(foto[mascara]), extrair(foto[recorte]))
                )
    juntos = np.diag(contagem)
    todos = contagem.sum(0) + contagem.sum(1) - juntos
    por_grupo = {GRUPOS[g]: round(float(juntos[g] / todos[g]), 3) for g in range(n) if todos[g]}
    todas = {k: sum((s[k] for s in superficies.values()), []) for k in ("coincide", "cor")}
    return {
        "nome": MODELOS[nome],
        "acerto": round(float(np.mean(list(por_grupo.values()))), 3),
        "pixels_certos": round(float(juntos.sum() / contagem.sum()), 3),
        "area_com_nome": round(certa / marcada, 3),
        "por_grupo": por_grupo,
        "superficies": {
            "coincide": resumo(todas["coincide"]),
            "cor": resumo(todas["cor"]),
            "por_grupo": {
                GRUPOS[g]: {"coincide": resumo(s["coincide"]), "cor": resumo(s["cor"])}
                for g, s in superficies.items()
                if len(s["cor"]) >= 15
            },
        },
    }


def avaliar(pasta: Path) -> dict:
    fotos = Fotos(pasta)
    saida = {"fotos": {k: len(v) for k, v in fotos.divisao.items()}, "camera": camera(fotos)}
    prontos = [m for m in MODELOS if (pasta / "previsto" / m).is_dir()]
    saida["modelos"] = {m: modelo(fotos, m) for m in prontos}
    return saida


if __name__ == "__main__":
    resultado = avaliar(Path(sys.argv[1]))
    destino = Path(__file__).parent.parent / "dados" / "avaliacao_cena.json"
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
