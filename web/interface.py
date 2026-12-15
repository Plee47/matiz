"""As partes vivas da página: o teste do olho e a conferência de uma cor nova."""

from html import escape

import numpy as np
from js import document
from pyodide.ffi import create_proxy

from matiz.catalogo import lab_de, ler
from matiz.cie import hex_para_rgb, rgb_para_hex
from matiz.olho import limiar, rodadas
from matiz.relatorio import separar
from matiz.triagem import AVALIAR, USAR, conferir


def el(nome: str):
    return document.getElementById(nome)


def decimal(valor: float, casas: int = 1) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def amostras(*cores: str) -> str:
    return "".join(f'<i style="background:{c}"></i>' for c in cores)


class Jogo:
    def __init__(self) -> None:
        self.sorte = np.random.default_rng()
        self.recomecar = create_proxy(lambda _: self.comecar())
        el("iguais").addEventListener("click", create_proxy(lambda _: self.responder(False)))
        el("diferentes").addEventListener("click", create_proxy(lambda _: self.responder(True)))
        self.comecar()

    def comecar(self) -> None:
        self.pares = rodadas(self.sorte)
        self.respostas: list[bool] = []
        el("par").hidden = el("jogo-rodape").hidden = False
        el("jogo-fim").hidden = True
        el("iguais").disabled = el("diferentes").disabled = False
        self.mostrar()

    def mostrar(self) -> None:
        a, b, _ = self.pares[len(self.respostas)]
        el("par").innerHTML = amostras(rgb_para_hex(a), rgb_para_hex(b))
        el("jogo-texto").textContent = f"Par {len(self.respostas) + 1} de {len(self.pares)}"

    def responder(self, viu: bool) -> None:
        self.respostas.append(viu)
        if len(self.respostas) < len(self.pares):
            self.mostrar()
        else:
            self.terminar()

    def terminar(self) -> None:
        juntas = sorted(
            zip(self.pares, self.respostas, strict=True), key=lambda item: (item[0][2], item[1])
        )
        corte = limiar([(par[2], viu) for par, viu in juntas])
        if corte is not None:
            titulo = f"Você começou a ver diferença perto de {decimal(corte)}"
        elif juntas[-1][1]:
            titulo = "Você viu diferença em todos os pares diferentes"
        else:
            titulo = "Nenhum par pareceu diferente para você"
        enganos = sum(viu for par, viu in juntas if par[2] == 0)
        texto = "Outra pessoa, outra tela ou outra luz dariam outro número."
        if enganos:
            quantos = "Um par era idêntico" if enganos == 1 else "Dois pares eram idênticos"
            texto = f"{quantos} e você viu diferença. {texto}"
        itens = "".join(
            f"<li><span>{amostras(rgb_para_hex(par[0]), rgb_para_hex(par[1]))}</span>"
            f"{decimal(par[2])}<small>{'diferentes' if viu else 'iguais'}</small></li>"
            for par, viu in juntas
        )
        el("par").hidden = el("jogo-rodape").hidden = True
        fim = el("jogo-fim")
        fim.innerHTML = (
            f"<h2>{titulo}</h2><p>{texto}</p>"
            f'<ul class="respostas">{itens}</ul>'
            '<p class="nota">O número é a diferença medida (ΔE). Abaixo dele, a sua resposta.</p>'
            '<button type="button" id="de-novo">Jogar de novo</button>'
        )
        fim.hidden = False
        el("de-novo").addEventListener("click", self.recomecar)


class Triagem:
    def __init__(self, catalogo: str) -> None:
        self.cores, _ = separar(ler(catalogo))
        self.lab = lab_de(self.cores)
        for campo in ("cor", "hex"):
            el(campo).disabled = False
            el(campo).addEventListener("input", create_proxy(self.mudou))
        self.mostrar(el("cor").value)

    def mudou(self, evento) -> None:
        try:
            cor = rgb_para_hex(hex_para_rgb(evento.target.value))
        except ValueError:
            el("parecer").innerHTML = "<p>Escreva a cor com seis dígitos, como #3366aa.</p>"
            return
        el("hex" if evento.target.id == "cor" else "cor").value = cor
        self.mostrar(cor)

    def mostrar(self, cor: str) -> None:
        parecer = conferir(hex_para_rgb(cor), self.cores, self.lab)
        perto, distancia = parecer.vizinhas[0]
        nome = escape(perto.nome)
        if parecer.decisao == USAR:
            titulo, motivo = f"Use {nome}", "Quase ninguém vê a diferença entre as duas."
        elif parecer.decisao == AVALIAR:
            titulo, motivo = f"Compare com {nome}", "São muito parecidas: alguém precisa olhar."
        else:
            titulo, motivo = "Pode cadastrar", f"A mais parecida é {nome}, acima do limite."
        itens = "".join(
            f'<li><i style="background:{c.hex}"></i>{escape(c.nome)}'
            f"<small>{c.codigo}, ΔE {decimal(d, 2)}</small></li>"
            for c, d in parecer.vizinhas
        )
        el("parecer").innerHTML = (
            f"<div><h3>{titulo}</h3><p>{motivo} Diferença de {decimal(distancia, 2)}.</p></div>"
            '<div class="lado" role="img" aria-label="A cor nova ao lado da mais parecida">'
            f'{amostras(cor, perto.hex)}</div><ul class="vizinhas">{itens}</ul>'
        )


def iniciar(catalogo: str) -> None:
    Jogo()
    Triagem(catalogo)
