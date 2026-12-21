"""Liga o pacote matiz às páginas. Roda num processo separado da tela, então nada aqui a trava.

Cada função pública de Ponte é um pedido que a página pode fazer. As respostas são dicionários
simples, enviados como JSON; imagens vão e voltam como bytes.
"""

import json
from dataclasses import asdict
from datetime import date

import numpy as np

from matiz.ambiente import Base, Item, resumir
from matiz.catalogo import lab_de, ler
from matiz.cena import Regiao, ampliar
from matiz.cena import ler as ler_cena
from matiz.cie import hex_para_rgb, rgb_para_hex, rgb_para_lab
from matiz.combinar import sugerir
from matiz.deltae import delta_e_2000
from matiz.limiar import LIMIARES, RODADAS, Sessao
from matiz.nomes import nomear
from matiz.paleta import Tom, equilibrar, extrair, ganhos_do_branco
from matiz.relatorio import separar
from matiz.repintar import onde_pintar, repintar
from matiz.triagem import conferir


def _rgb(dados) -> np.ndarray:
    return np.frombuffer(dados, np.uint8).reshape(-1, 3)


def _tom(t: Tom) -> dict:
    return {"hex": t.hex, "parte": t.parte, "nome": nomear(hex_para_rgb(t.hex))}


def porcentos(partes: dict[str, float]) -> dict[str, int]:
    """Arredonda de modo que a soma dê 100: a sobra vai para quem perdeu mais no corte."""
    cheias = {k: int(100 * v) for k, v in partes.items()}
    falta = 100 - sum(cheias.values())
    for k in sorted(partes, key=lambda k: cheias[k] - 100 * partes[k])[:falta]:
        cheias[k] += 1
    return cheias


class Ponte:
    def __init__(self, catalogo: str) -> None:
        self.cores, _ = separar(ler(catalogo))
        self.lab = lab_de(self.cores)
        self.base = Base()
        self.ganhos = np.ones(3)
        self.sessao: Sessao | None = None
        self.tons: list[Tom] = []
        self.imagem = self.dentro = None
        self.tinta: dict[int, np.ndarray] = {}
        self.regioes: list[Regiao] = []

    # Teste do olho

    def teste_comecar(self) -> dict:
        self.sessao = Sessao(np.random.default_rng())
        return self._rodada()

    def teste_responder(self, escolhido: int) -> dict:
        feita = self.sessao.atual
        acertou = self.sessao.responder(int(escolhido))
        saida = {"acertou": acertou, "era": feita.diferente, "delta": feita.delta}
        return saida | self._rodada()

    def _rodada(self) -> dict:
        s = self.sessao
        baixo, meio, alto = s.estimador.faixa()
        return {
            "feitas": len(s.feitas),
            "total": RODADAS,
            "acabou": s.acabou,
            "cores": s.atual.cores,
            "limiares": LIMIARES.round(4).tolist(),
            "curva": s.estimador.curva().round(5).tolist(),
            "faixa": [baixo, meio, alto],
        }

    # Catálogo

    def conferir(self, cor: str) -> dict:
        parecer = conferir(hex_para_rgb(cor), self.cores, self.lab)
        return {
            "decisao": parecer.decisao,
            "vizinhas": [self._do_catalogo(c) | {"delta": d} for c, d in parecer.vizinhas],
        }

    def _do_catalogo(self, cor) -> dict:
        return {"codigo": cor.codigo, "nome": cor.nome, "hex": cor.hex}

    # Câmera

    def folha(self, pixels) -> dict:
        """Usa o que está na mira como branco."""
        try:
            self.ganhos = ganhos_do_branco(_rgb(pixels))
        except ValueError as erro:
            texto = f"Isso está {erro}. Aponte para uma folha de papel bem iluminada."
            return {"certo": False, "texto": texto}
        texto = "Luz ajustada pela folha. Se mudar de cômodo ou de lâmpada, ajuste de novo."
        return {"certo": True, "texto": texto}

    def sem_folha(self) -> dict:
        self.ganhos = np.ones(3)
        return {}

    def ao_vivo(self, pixels) -> dict:
        cor = np.rint(equilibrar(np.median(_rgb(pixels), axis=0), self.ganhos))
        return {"hex": rgb_para_hex(cor), "nome": nomear(cor)}

    def capturar(
        self, rgba, largura: int, altura: int, dentro, ponto: bool, x=None, y=None
    ) -> dict:
        """Mede o que foi tocado e guarda a imagem, para quem quiser experimentar outra cor.

        Com a posição do toque, `tom` é a cor que estava debaixo do dedo.
        """
        imagem = self._foto(rgba, largura, altura)
        self.dentro = np.frombuffer(dentro, np.uint8).reshape(altura, largura) > 0
        rgb = imagem[self.dentro]
        if ponto:
            # Um toque num ponto quer uma cor só: a mediana ignora o ruído em volta.
            self.tons = [Tom(rgb_para_hex(np.rint(np.median(rgb, axis=0))), 1.0)]
        else:
            self.tons = extrair(rgb)
        return self._medida(0 if x is None else self._tom_em(int(x), int(y)))

    def _foto(self, rgba, largura: int, altura: int) -> np.ndarray:
        """A foto como será medida: com a luz ajustada pela folha, se houver ajuste."""
        imagem = np.frombuffer(rgba, np.uint8).reshape(int(altura), int(largura), 4)[..., :3]
        if not np.allclose(self.ganhos, 1):
            imagem = np.rint(equilibrar(imagem, self.ganhos)).astype(np.uint8)
        self.imagem, self.tinta = imagem, {}
        return imagem

    def _medida(self, tom: int) -> dict:
        parecidas = self.base.parecidas(self.tons[0].hex)
        ja = None
        if parecidas:
            item, d = parecidas[0]
            ja = {"nome": item.nome, "ambiente": item.ambiente, "delta": d}
        return {"tons": [_tom(t) for t in self.tons], "tom": tom, "parecida": ja}

    def _tom_em(self, x: int, y: int, raio: int = 3) -> int:
        perto = self.imagem[max(0, y - raio) : y + raio + 1, max(0, x - raio) : x + raio + 1]
        cor = rgb_para_lab(np.median(perto.reshape(-1, 3), axis=0))
        tons = rgb_para_lab(np.array([hex_para_rgb(t.hex) for t in self.tons]))
        return int(delta_e_2000(cor, tons).argmin())

    def sobre_o_tom(self, qual: int) -> dict:
        """A cor do catálogo mais próxima de um tom, e outras para pôr no lugar dele.

        Se o tom for neutro, as sugestões partem dos outros.
        """
        outros = [t for i, t in enumerate(self.tons) if i != qual]
        achadas = sugerir([self.tons[qual], *outros], self.cores, self.lab)
        return {
            "catalogo": self.conferir(self.tons[qual].hex)["vizinhas"][0],
            "sugestoes": [self._do_catalogo(c) | {"regra": regra} for regra, c in achadas],
        }

    def pintar(self, qual: int, cor: str | None) -> bytes:
        """A foto em RGBA com um dos tons trocado. Sem cor, devolve a foto como foi medida."""
        imagem = self.imagem
        if cor:
            if qual not in self.tinta:
                self.tinta[qual] = onde_pintar(imagem, self.dentro, self.tons, qual)
            de = hex_para_rgb(self.tons[qual].hex)
            imagem = repintar(imagem, self.tinta[qual], de, hex_para_rgb(cor))
        cheia = np.full((*imagem.shape[:2], 1), 255, np.uint8)
        return np.concatenate([imagem, cheia], axis=2).tobytes()

    # Ambiente inteiro

    def cena(self, rgba, grupo, certeza, recortes, sobre: str) -> dict:
        """Lê a foto inteira: cada coisa que aparece nela, com o nome e as cores.

        `grupo` e `certeza` são os mapas do modelo de cena, no tamanho em que ele viu a foto.
        `recortes` traz, um depois do outro, os objetos que o reconhecimento recortou. `sobre` diz
        o tamanho da foto e dos mapas, e o nome e a marca de cada objeto.
        """
        sobre = json.loads(sobre)
        imagem = self._foto(rgba, sobre["largura"], sobre["altura"])
        formato = imagem.shape[:2]
        grupos, certezas = (
            ampliar(np.frombuffer(m, np.uint8).reshape(sobre["mapa"][::-1]), *formato)
            for m in (grupo, certeza)
        )
        objetos = sobre["objetos"]
        dentro = np.frombuffer(recortes, np.uint8).reshape(len(objetos), *formato) > 0
        achados = [(o["nome"], d, o["marca"]) for o, d in zip(objetos, dentro, strict=True)]
        lidas = ler_cena(imagem, grupos, certezas / 255, achados)
        self.regioes = [r for r in lidas if r.tons][:250]
        return {
            "regioes": [
                {
                    "nome": r.nome,
                    "parte": r.parte,
                    "caixa": r.caixa,
                    "tons": [_tom(t) for t in r.tons],
                }
                for r in self.regioes
            ]
        }

    def cena_mapa(self) -> bytes:
        """De qual coisa da lista é cada pixel. 255 quer dizer nenhuma."""
        mapa = np.full(self.imagem.shape[:2], 255, np.uint8)
        for i, r in enumerate(self.regioes):
            mapa[r.onde] = i
        return mapa.tobytes()

    def cena_abrir(self, qual: int) -> dict:
        """Passa uma coisa da lista para o painel de medida, onde dá para experimentar outra cor."""
        regiao = self.regioes[int(qual)]
        self.dentro, self.tons, self.tinta = regiao.onde, regiao.tons, {}
        return self._medida(0)

    def cena_guardar(self, ambiente: str, itens: str) -> dict:
        """Guarda de uma vez as coisas escolhidas. Cada item diz qual é, o nome e o retrato."""
        hoje = date.today().isoformat()
        itens = json.loads(itens)
        for item in itens:
            regiao = self.regioes[int(item["qual"])]
            self.base.guardar(
                ambiente, item["nome"] or regiao.nome, regiao.tons, hoje, item["imagem"]
            )
        return self._casa() | {"quantas": len(itens)}

    # Base por cômodo

    def base_abrir(self, texto: str) -> dict:
        self.base = Base.de_json(texto) if texto else Base()
        return self._casa()

    def base_guardar(self, ambiente: str, nome: str, imagem: str, ideia: str, qual: int) -> dict:
        item = self.base.guardar(
            ambiente, nome, self.tons, date.today().isoformat(), imagem, ideia, int(qual)
        )
        return self._casa() | {"nome": item.nome, "ambiente": item.ambiente}

    def base_apagar(self, numero: int) -> dict:
        self.base.apagar(int(numero))
        return self._casa()

    def base_csv(self) -> dict:
        return {"csv": self.base.para_csv()}

    def _casa(self) -> dict:
        return {
            "json": self.base.para_json(),
            "ambientes": [self._ambiente(a, self.base.de(a)) for a in self.base.ambientes()],
        }

    def _ambiente(self, nome: str, itens: list[Item]) -> dict:
        r = resumir(itens)
        tons = [{"hex": cor, "parte": p, "nome": nomear(hex_para_rgb(cor))} for cor, p in r["tons"]]
        return {
            "nome": nome,
            "tons": tons,
            "partes": {k: v for k, v in porcentos(r["partes"]).items() if v},
            "claridade": r["luminosidade"],
            "iguais": [[a.nome, b.nome, d] for a, b, d in r["pares"][:1]],
            "itens": [
                asdict(i)
                | {
                    "tons": [_tom(t) for t in i.tons],
                    "ideia_nome": self._nome_no_catalogo(i.ideia),
                }
                for i in itens
            ],
        }

    def _nome_no_catalogo(self, cor: str) -> str:
        """O nome da cor do catálogo, se for uma delas; senão, o nome comum."""
        if not cor:
            return ""
        d = delta_e_2000(rgb_para_lab(hex_para_rgb(cor)), self.lab)
        perto = int(d.argmin())
        return self.cores[perto].nome if d[perto] < 0.01 else nomear(hex_para_rgb(cor))


def abrir(catalogo: str):
    """Devolve a função que atende os pedidos da página."""
    ponte = Ponte(catalogo)

    def atender(acao: str, *valores):
        if acao.startswith("_"):
            raise ValueError(f"pedido desconhecido: {acao}")
        # Os vetores do JavaScript chegam como um invólucro: aqui viram bytes do Python.
        valores = [v.to_py() if hasattr(v, "to_py") else v for v in valores]
        saida = getattr(ponte, acao)(*valores)
        return saida if isinstance(saida, bytes) else json.dumps(saida, ensure_ascii=False)

    return atender
