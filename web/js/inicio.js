import { montarEspaco } from "./espaco.js";
import { linhas, tabela } from "./graficos.js";
import { montarOlho } from "./olho.js";
import { montarPintura } from "./pintura.js";
import { $, numero } from "./util.js";

const dados = await (await fetch("dados.json")).json();
const total = dados.espaco.cores.length;

const espaco = montarEspaco(dados.espaco);
montarOlho({ aoTerminar: espaco.usar, quantas: espaco.quantas, total });
montarPintura().catch((erro) => console.error("A pintura não abriu:", erro));

// Um ponto a cada 25 pedidos basta para a curva e deixa a dica leve.
const pedidos = Array.from({ length: Math.ceil(total / 25) }, (_, i) => i * 25 + 1);
if (pedidos.at(-1) !== total) pedidos.push(total);
const conferidos = pedidos.map((p) => dados.acumulo[p - 1]);
const marcasY = [0, 500, 1000, 1500, 2000, 2500];
const { teste } = dados;

const desenhos = [
  linhas($("g-limite"), {
    x: dados.limites,
    series: [
      { nome: "têm irmã", cor: "var(--serie-1)", y: dados.com_irma, ajuste: -5 },
      { nome: "sobram", cor: "var(--serie-2)", y: dados.sobram, ajuste: 5 },
    ],
    marcasX: [1, 2, 3, 4, 5],
    marcasY,
    rotuloX: "Limite de diferença",
  }),
  linhas($("g-acumulo"), {
    x: pedidos,
    series: [
      { nome: "sem conferir", cor: "var(--serie-1)", y: pedidos },
      { nome: "conferindo", cor: "var(--serie-2)", y: conferidos },
    ],
    marcasX: [500, 1000, 1500, 2000],
    marcasY,
    rotuloX: "Cores pedidas",
  }),
  linhas($("g-teste"), {
    x: teste.fixo.map((_, i) => i + 1),
    series: [
      { nome: "fixas", cor: "var(--serie-2)", y: teste.fixo, ajuste: -4 },
      { nome: "escolhidas", cor: "var(--serie-1)", y: teste.adaptativo, ajuste: 5 },
    ],
    marcasX: [4, 8, 12, 16, 20, 24],
    marcasY: [0, 0.2, 0.4, 0.6, 0.8],
    formato: (v) => `${numero(v * 100)}%`,
    rotuloX: "Perguntas respondidas",
  }),
];
const desenharTudo = () => desenhos.forEach((desenho) => desenho());
desenharTudo();
document.fonts?.ready.then(desenharTudo);

let largura = innerWidth;
let espera;
addEventListener("resize", () => {
  if (innerWidth === largura) return; // no celular, a barra do navegador muda só a altura
  largura = innerWidth;
  clearTimeout(espera);
  espera = setTimeout(desenharTudo, 120);
});

tabela(
  $("t-limite"),
  ["Limite", "Têm irmã", "Sobram"],
  dados.limites.map((l, i) => [numero(l, 2), numero(dados.com_irma[i]), numero(dados.sobram[i])]),
);
tabela(
  $("t-acumulo"),
  ["Cores pedidas", "Catálogo conferindo"],
  pedidos
    .map((p, i) => [numero(p), numero(conferidos[i])])
    .filter((_, i) => i % 8 === 0 || i === pedidos.length - 1),
);
