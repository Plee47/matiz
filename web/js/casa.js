// As cores guardadas por cômodo. A base vive no navegador; quem a organiza e resume é o Python.

import { pedir } from "./python.js";
import { $, limpar, numero } from "./util.js";

const CHAVE = "matiz-base";
export const SUGESTOES = ["Sala", "Cozinha", "Quarto", "Banheiro"];
let ambientes = [];

export const nomesDosAmbientes = () => [
  ...new Set([...ambientes.map((a) => a.nome), ...SUGESTOES]),
];

function gravar(json) {
  try {
    localStorage.setItem(CHAVE, json);
    return true;
  } catch (erro) {
    console.error(erro); // sem espaço, ou aba anônima
    return false;
  }
}

function mostrar(casa) {
  ambientes = casa.ambientes;
  const vazia = !ambientes.length;
  $("baixar").hidden = vazia;
  $("entrada-casa").hidden = vazia;
  $("ambientes").innerHTML = vazia
    ? '<p class="vazio">Nada guardado ainda. Toque num objeto pela câmera, e ele aparece aqui com as cores, no cômodo que você escolher.</p>'
    : ambientes.map(cartao).join("");
}

function cartao(a, indice) {
  const partes = Object.entries(a.partes).map(([nome, v]) => `${v}% ${nome}`);
  let texto = `Cores ${partes.join(", ")}. Claridade ${numero(a.claridade)} de 100.`;
  for (const [um, outro, d] of a.iguais)
    texto += ` ${limpar(um)} e ${limpar(outro)} têm quase a mesma cor (diferença ${numero(d, 1)}).`;
  const faixa = a.tons.map((t) => `<i style="background:${t.hex};flex:${t.parte}"></i>`).join("");
  return (
    `<section class="ambiente"><div class="ambiente-topo"><h3>${limpar(a.nome)}</h3>` +
    `<button type="button" data-cartela="${indice}">Baixar cartela</button></div>` +
    `<div class="faixa">${faixa}</div><p class="leve">${texto}</p>` +
    `<ul class="itens">${a.itens.map(linha).join("")}</ul></section>`
  );
}

function linha(item) {
  const cores = item.tons
    .map((t) => `<span><i class="bolinha" style="background:${t.hex}"></i>${t.nome}</span>`)
    .join("");
  const ideia = item.ideia
    ? `<p class="ideia">Ideia: <i class="bolinha" style="background:${item.ideia}"></i>${limpar(item.ideia_nome)}</p>`
    : "";
  return (
    `<li><img src="${limpar(item.imagem)}" alt="" /><div><b>${limpar(item.nome)}</b>` +
    `<div class="cores">${cores}</div>${ideia}</div>` +
    `<button type="button" data-apagar="${item.id}" aria-label="Apagar ${limpar(item.nome)}">Apagar</button></li>`
  );
}

export async function guardar(ambiente, nome, imagem, ideia, tom) {
  const casa = await pedir("base_guardar", ambiente, nome, imagem, ideia, tom);
  const gravou = gravar(casa.json);
  mostrar(casa);
  const aviso = gravou ? "" : " Mas o navegador não deixou gravar: baixe o CSV antes de sair.";
  return `${casa.nome} está em ${casa.ambiente}.${aviso}`;
}

// Várias coisas de uma vez, lidas da mesma foto.
export async function guardarVarias(ambiente, itens) {
  const casa = await pedir("cena_guardar", ambiente, JSON.stringify(itens));
  const gravou = gravar(casa.json);
  mostrar(casa);
  const aviso = gravou ? "" : " Mas o navegador não deixou gravar: baixe o CSV antes de sair.";
  const quantas = casa.quantas === 1 ? "1 coisa guardada" : `${casa.quantas} coisas guardadas`;
  return `${quantas} em ${ambiente}.${aviso}`;
}

function baixarArquivo(conteudo, nome) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(conteudo);
  link.download = nome;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

// A cartela do cômodo, numa imagem boa para mandar a alguém: as cores de hoje e as ideias.
async function cartela(a) {
  const [L, A, margem] = [1080, 1350, 72];
  const tela = document.createElement("canvas");
  [tela.width, tela.height] = [L, A];
  const ctx = tela.getContext("2d");
  const letra = (peso, corpo) => (ctx.font = `${peso} ${corpo}px "Atkinson Hyperlegible Next", sans-serif`);
  await document.fonts?.ready;
  ctx.fillStyle = "#f0f0f0";
  ctx.fillRect(0, 0, L, A);

  const ideias = a.itens.filter((i) => i.ideia).slice(0, 4);
  const tons = a.tons.slice(0, 6);
  const altura = ideias.length ? 700 : 940;
  const soma = tons.reduce((s, t) => s + t.parte, 0);
  let x = 0;
  for (const t of tons) {
    const w = (t.parte / soma) * L;
    ctx.fillStyle = t.hex;
    ctx.fillRect(x, 0, w + 1, altura);
    x += w;
  }
  ctx.fillStyle = "#171717";
  letra(800, 96);
  ctx.fillText(a.nome, margem, altura + 130, L - 2 * margem);
  letra(500, 32);
  tons.forEach((t, i) => {
    const [cx, cy] = [margem + (i % 3) * 316, altura + 200 + Math.floor(i / 3) * 52];
    ctx.fillStyle = t.hex;
    ctx.beginPath();
    ctx.arc(cx + 14, cy - 10, 14, 0, 7);
    ctx.fill();
    ctx.fillStyle = "#171717";
    ctx.fillText(t.nome, cx + 40, cy, 264);
  });
  if (ideias.length) {
    const topo = altura + 330;
    letra(800, 36);
    ctx.fillText("Ideias", margem, topo);
    ideias.forEach((item, i) => {
      const w = (L - 2 * margem - 3 * 20) / 4;
      const cx = margem + i * (w + 20);
      ctx.fillStyle = item.ideia;
      ctx.fillRect(cx, topo + 28, w, 130);
      ctx.fillStyle = "#171717";
      letra(700, 26);
      ctx.fillText(item.nome, cx, topo + 196, w);
      letra(400, 24);
      ctx.fillText(item.ideia_nome, cx, topo + 228, w);
    });
  }
  letra(500, 24);
  ctx.fillStyle = "#595959";
  ctx.fillText("Matiz", margem, A - 36);
  tela.toBlob((imagem) => baixarArquivo(imagem, `cartela-${a.nome.toLowerCase()}.png`));
}

export async function abrirCasa() {
  $("ambientes").addEventListener("click", async ({ target }) => {
    const { apagar, cartela: indice } = target.closest("button")?.dataset ?? {};
    if (indice) return cartela(ambientes[indice]);
    if (!apagar) return;
    const casa = await pedir("base_apagar", Number(apagar));
    gravar(casa.json);
    mostrar(casa);
  });
  $("baixar").addEventListener("click", async () => {
    const { csv } = await pedir("base_csv");
    // O BOM faz o Excel abrir os acentos certos.
    baixarArquivo(new Blob(["﻿", csv], { type: "text/csv" }), "cores-da-casa.csv");
  });

  mostrar({ ambientes: [] });
  let texto = "";
  try {
    texto = localStorage.getItem(CHAVE) ?? "";
  } catch {
    return; // sem acesso ao que foi guardado
  }
  try {
    mostrar(await pedir("base_abrir", texto));
  } catch (erro) {
    // Guarda o que não deu para ler, em vez de gravar uma base vazia por cima.
    console.error("base ilegível:", erro);
    if (texto) localStorage.setItem(`${CHAVE}-com-defeito`, texto);
  }
}
