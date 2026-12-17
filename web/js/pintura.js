// A demonstração da xícara: a mesma pintura da câmera, com uma foto pronta.

import { pedir, pronto } from "./python.js";
import { $, limpar } from "./util.js";

async function abrirImagem(endereco) {
  const imagem = new Image();
  imagem.src = endereco;
  await imagem.decode();
  return imagem;
}

export async function montarPintura() {
  const canvas = $("xicara");
  const { width: L, height: A } = canvas;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const [foto, recorte] = await Promise.all([
    abrirImagem("xicara.jpg"),
    abrirImagem("xicara-recorte.png"),
  ]);
  ctx.drawImage(recorte, 0, 0);
  const dentro = Uint8Array.from(
    { length: L * A },
    ((dados) => (_, i) => dados[4 * i] > 127)(ctx.getImageData(0, 0, L, A).data),
  );
  ctx.drawImage(foto, 0, 0);
  const original = ctx.getImageData(0, 0, L, A);

  await pronto;
  const pixels = new Uint8Array(original.data);
  const { tons } = await pedir("capturar", pixels, L, A, dentro, false);
  // O vermelho da louça, e não o metal da colher nem o preto da sombra.
  const qual = Math.max(0, tons.findIndex((t) => /vermelho|marrom/.test(t.nome)));

  const { sugestoes } = await pedir("sobre_o_tom", qual);

  let vez = 0;
  async function pintar(cor) {
    const minha = ++vez;
    if (!cor) return ctx.putImageData(original, 0, 0);
    const bytes = await pedir("pintar", qual, cor);
    if (minha !== vez) return; // a pessoa já pediu outra cor
    ctx.putImageData(new ImageData(new Uint8ClampedArray(bytes.buffer), L, A), 0, 0);
  }

  const lata = (cor, fundo, nome, detalhe) =>
    `<button type="button" class="amostra" data-cor="${cor}" aria-pressed="false"><i style="background:${fundo}"></i><span>${limpar(nome)}<small>${detalhe}</small></span></button>`;
  const escolhidas = sugestoes.filter((s) => !s.regra.startsWith("mais "));
  $("latas").innerHTML =
    lata("", tons[qual].hex, "Original", "como na foto") +
    escolhidas.map((s) => lata(s.hex, s.hex, s.nome, s.regra)).join("") +
    `<label class="amostra lata-livre"><i id="livre" style="background:#777777"></i><span>Outra<small>você escolhe</small></span><input type="color" id="cor-livre" value="#2f7d8f" aria-label="Escolher outra cor" /></label>`;

  const botoes = [...$("latas").querySelectorAll("button")];
  function escolher(botao) {
    for (const b of botoes) b.setAttribute("aria-pressed", String(b === botao));
    pintar(botao ? botao.dataset.cor : $("cor-livre").value);
  }
  for (const b of botoes) b.addEventListener("click", () => escolher(b));
  $("cor-livre").addEventListener("input", (e) => {
    $("livre").style.background = e.target.value;
    escolher(null);
  });
  escolher(botoes[1 + escolhidas.findIndex((s) => s.regra === "oposta")]);
}
