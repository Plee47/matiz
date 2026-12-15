"""A página da câmera: mede o que a visão recortou e cuida da base por ambiente.

O visao.js entrega só os pixels do que foi tocado. Cor, nome, paleta e base são feitos aqui.
"""

from datetime import date
from html import escape

import numpy as np
from interface import decimal, el
from js import URL, Blob, console, document, localStorage
from pyodide.ffi import create_proxy, to_js

from matiz.ambiente import Base, Item, resumir
from matiz.cie import hex_para_rgb, rgb_para_hex
from matiz.nomes import nomear
from matiz.paleta import Tom, equilibrar, extrair, ganhos_do_branco

CHAVE = "matiz-base"
SUGESTOES = ["Sala", "Cozinha", "Quarto", "Banheiro"]


def nome_de(cor: str) -> str:
    return nomear(hex_para_rgb(cor))


def porcentos(partes: dict[str, float]) -> dict[str, int]:
    """Arredonda de modo que a soma dê 100: a sobra vai para quem perdeu mais no corte."""
    cheias = {k: int(100 * v) for k, v in partes.items()}
    falta = 100 - sum(cheias.values())
    for k in sorted(partes, key=lambda k: cheias[k] - 100 * partes[k])[:falta]:
        cheias[k] += 1
    return cheias


def faixa(tons: list[tuple[str, float]]) -> str:
    return "".join(f'<i style="background:{cor};flex:{parte:.3f}"></i>' for cor, parte in tons)


def lista(tons: list[Tom]) -> str:
    itens = "".join(
        f'<li><i style="background:{t.hex}"></i>{nome_de(t.hex)} {t.hex}</li>' for t in tons
    )
    return f'<ul class="lista-tons">{itens}</ul>'


class Estudio:
    def __init__(self) -> None:
        self.ganhos = np.ones(3)
        self.tons: list[Tom] = []
        self.imagem = ""
        self.base = self.carregar()
        self.ultimo_lugar = ""
        el("captura").addEventListener("submit", create_proxy(self.guardar))
        el("descartar").addEventListener("click", create_proxy(lambda _: self.fechar()))
        el("lugares").addEventListener("click", create_proxy(self.escolher_lugar))
        el("ambiente").addEventListener("input", create_proxy(lambda _: self.marcar_lugar()))
        el("base").addEventListener("click", create_proxy(self.apagar))
        el("baixar").addEventListener("click", create_proxy(self.baixar))
        self.mostrar_base()

    # Medição

    def pixels(self, dados) -> np.ndarray:
        return np.asarray(dados.to_py(), dtype=float).reshape(-1, 3)

    def ao_vivo(self, dados) -> None:
        cor = equilibrar(np.median(self.pixels(dados), axis=0), self.ganhos)
        texto = rgb_para_hex(np.rint(cor))
        el("ao-vivo").innerHTML = f'<i style="background:{texto}"></i>{nome_de(texto)}'

    def folha(self, dados) -> str:
        """Usa o que está na mira como branco. Devolve o recado para quem está usando."""
        try:
            self.ganhos = ganhos_do_branco(self.pixels(dados))
        except ValueError as erro:
            return f"Isso está {erro}. Aponte para uma folha de papel bem iluminada."
        return "Luz ajustada pela folha. Se mudar de cômodo ou de lâmpada, ajuste de novo."

    def sem_folha(self) -> None:
        self.ganhos = np.ones(3)

    def capturar(self, dados, rotulo: str, imagem: str, ponto: bool) -> None:
        rgb = equilibrar(self.pixels(dados), self.ganhos)
        if ponto:
            # Um toque num ponto quer uma cor só: a mediana ignora o ruído em volta.
            self.tons = [Tom(rgb_para_hex(np.rint(np.median(rgb, axis=0))), 1.0)]
        else:
            self.tons = extrair(rgb)
        self.imagem = imagem
        principal = self.tons[0].hex
        nome = nome_de(principal)
        el("captura-titulo").textContent = rotulo or nome.capitalize()
        el("captura-tons").innerHTML = faixa([(t.hex, t.parte) for t in self.tons])
        velha = document.getElementById("captura-lista")
        if velha:
            velha.remove()
        el("captura-tons").insertAdjacentHTML(
            "afterend", f'<div id="captura-lista">{lista(self.tons)}</div>'
        )
        el("captura-igual").textContent = self.ja_existe(principal)
        el("miniatura").src = imagem
        el("nome").value = rotulo
        el("nome").placeholder = nome.capitalize()
        self.mostrar_lugares()
        el("captura").hidden = False
        el("captura").scrollIntoView(to_js({"block": "nearest"}))

    def ja_existe(self, cor: str) -> str:
        parecidas = self.base.parecidas(cor)
        if not parecidas:
            return "Nenhuma cor parecida guardada ainda."
        item, d = parecidas[0]
        return f"Parecida com {item.nome}, em {item.ambiente} (diferença {decimal(d)})."

    # Base

    def carregar(self) -> Base:
        texto = localStorage.getItem(CHAVE)
        if not texto:
            return Base()
        try:
            return Base.de_json(texto)
        except (ValueError, TypeError, KeyError) as erro:
            # Guarda o que não deu para ler, em vez de gravar uma base vazia por cima.
            localStorage.setItem(f"{CHAVE}-com-defeito", texto)
            console.error(f"base ilegível: {erro}")
            return Base()

    def salvar(self) -> bool:
        try:
            localStorage.setItem(CHAVE, self.base.para_json())
            return True
        except Exception as erro:  # o navegador recusa quando falta espaço ou em aba anônima
            console.error(str(erro))
            return False

    def guardar(self, evento) -> None:
        evento.preventDefault()
        lugar = el("ambiente").value
        if not lugar.strip():
            el("recado").textContent = "Escolha um cômodo ou escreva o nome da sessão."
            el("ambiente").focus()
            return
        item = self.base.guardar(
            lugar, el("nome").value, self.tons, date.today().isoformat(), self.imagem
        )
        self.ultimo_lugar = item.ambiente
        recado = f"{item.nome} está em {item.ambiente}."
        if not self.salvar():
            recado += " Mas o navegador não deixou gravar: baixe o CSV antes de fechar a página."
        el("recado").textContent = recado
        self.fechar()
        self.mostrar_base()

    def fechar(self) -> None:
        el("captura").hidden = True
        self.tons = []

    def apagar(self, evento) -> None:
        botao = evento.target.closest("button[data-apagar]")
        if botao:
            self.base.apagar(int(botao.getAttribute("data-apagar")))
            self.salvar()
            self.mostrar_base()

    def mostrar_lugares(self) -> None:
        lugares = list(dict.fromkeys([*self.base.ambientes(), *SUGESTOES]))
        el("lugares").innerHTML = "".join(
            f'<button type="button" aria-pressed="false">{escape(x)}</button>' for x in lugares
        )
        el("ambiente").value = self.ultimo_lugar
        self.marcar_lugar()

    def escolher_lugar(self, evento) -> None:
        botao = evento.target.closest("button")
        if botao:
            el("ambiente").value = botao.textContent
            self.marcar_lugar()

    def marcar_lugar(self) -> None:
        atual = el("ambiente").value.strip().casefold()
        for botao in el("lugares").children:
            igual = botao.textContent.casefold() == atual
            botao.setAttribute("aria-pressed", "true" if igual else "false")

    def mostrar_base(self) -> None:
        el("baixar").hidden = not self.base.itens
        if not self.base.itens:
            el("base").innerHTML = (
                '<p class="vazio">Nada guardado ainda. Cada objeto que você capturar aparece aqui, '
                "no cômodo que você escolher.</p>"
            )
            return
        el("base").innerHTML = "".join(
            self.cartao(a, self.base.de(a)) for a in self.base.ambientes()
        )

    def cartao(self, ambiente: str, itens: list[Item]) -> str:
        r = resumir(itens)
        partes = [f"{v}% {k}" for k, v in porcentos(r["partes"]).items() if v]
        texto = f"Cores: {', '.join(partes)}. Claridade média {r['luminosidade']:.0f} de 100."
        if r["pares"]:
            a, b, d = r["pares"][0]
            texto += (
                f" {escape(a.nome)} e {escape(b.nome)} têm quase a mesma cor "
                f"(diferença {decimal(d)})."
            )
        linhas = "".join(
            f'<li><img src="{escape(i.imagem)}" alt="" /><div><b>{escape(i.nome)}</b>'
            f'{lista(i.tons)}</div><button type="button" data-apagar="{i.id}" '
            f'aria-label="Apagar {escape(i.nome)}">Apagar</button></li>'
            for i in itens
        )
        return (
            f'<section class="cartao ambiente"><h3>{escape(ambiente)}</h3>'
            f'<div class="tons">{faixa(r["tons"])}</div><p>{texto}</p>'
            f'<ul class="itens">{linhas}</ul></section>'
        )

    def baixar(self, _) -> None:
        # O BOM faz o Excel abrir os acentos certos.
        partes = to_js(["﻿" + self.base.para_csv()])
        endereco = URL.createObjectURL(Blob.new(partes, type="text/csv"))
        link = document.createElement("a")
        link.href, link.download = endereco, "cores-da-casa.csv"
        link.click()
        URL.revokeObjectURL(endereco)


def iniciar(_catalogo: str) -> None:
    global estudio, ao_vivo, folha, sem_folha, capturar
    estudio = Estudio()
    ao_vivo, folha = estudio.ao_vivo, estudio.folha
    sem_folha, capturar = estudio.sem_folha, estudio.capturar
    el("recado").textContent = ""
