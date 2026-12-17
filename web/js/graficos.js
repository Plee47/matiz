// Gráfico de linhas com o nome no fim de cada uma, cursor vertical e dica com os valores.

import { numero } from "./util.js";

const curto = (v) => v.toLocaleString("pt-BR", { useGrouping: "always" });

function posicionar(dica, x, y, largura) {
  const w = dica.offsetWidth;
  const esquerda = x + 14 + w > largura ? Math.max(0, x - w - 14) : x + 14;
  dica.style.transform = `translate(${esquerda}px, ${Math.max(0, y - 30)}px)`;
}

export function linhas(caixa, { x, series, marcasX, marcasY, rotuloX, formato = (v) => numero(v) }) {
  return function desenhar() {
    const L = caixa.clientWidth;
    const A = caixa.clientHeight;
    const m = { e: 46, d: 112, t: 10, b: 44 };
    const minX = x[0];
    const maxX = x[x.length - 1];
    const maxY = marcasY[marcasY.length - 1];
    const px = (v) => m.e + ((v - minX) / (maxX - minX)) * (L - m.e - m.d);
    const py = (v) => A - m.b - (v / maxY) * (A - m.t - m.b);
    let s = "";
    for (const v of marcasY) {
      s += `<line x1="${m.e}" x2="${L - m.d}" y1="${py(v)}" y2="${py(v)}" stroke="var(--linha)"/>`;
      s += `<text x="${m.e - 8}" y="${py(v) + 4}" text-anchor="end">${formato(v)}</text>`;
    }
    const apertado = (L - m.e - m.d) / marcasX.length < 48;
    for (const v of marcasX.filter((_, i) => !apertado || i % 2))
      s += `<text x="${px(v)}" y="${A - m.b + 20}" text-anchor="middle">${numero(v)}</text>`;
    s += `<text x="${(m.e + L - m.d) / 2}" y="${A - 3}" text-anchor="middle">${rotuloX}</text>`;
    for (const { nome, cor, y, ajuste = 0 } of series) {
      const fim = py(y[y.length - 1]);
      const caminho = y.map((v, i) => `${px(x[i]).toFixed(1)},${py(v).toFixed(1)}`).join("L");
      s += `<path d="M${caminho}" fill="none" stroke="${cor}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>`;
      s += `<circle cx="${px(maxX)}" cy="${fim}" r="5" fill="${cor}" stroke="var(--fundo)" stroke-width="2"/>`;
      s += `<text class="nome" x="${px(maxX) + 11}" y="${fim + 4 + ajuste}">${nome}</text>`;
    }
    s += `<line class="cursor" y1="${m.t}" y2="${A - m.b}" stroke="var(--tinta)" visibility="hidden"/>`;
    const nomes = series.map((q) => q.nome).join(" e ");
    caixa.innerHTML = `<svg viewBox="0 0 ${L} ${A}" role="img" aria-label="${rotuloX}: ${nomes}">${s}</svg><div class="dica" hidden></div>`;

    const dica = caixa.querySelector(".dica");
    const cursor = caixa.querySelector(".cursor");
    caixa.onpointermove = (e) => {
      const r = caixa.getBoundingClientRect();
      const alvo = minX + ((e.clientX - r.left - m.e) / (L - m.e - m.d)) * (maxX - minX);
      let i = 0;
      x.forEach((v, j) => {
        if (Math.abs(v - alvo) < Math.abs(x[i] - alvo)) i = j;
      });
      cursor.setAttribute("x1", px(x[i]));
      cursor.setAttribute("x2", px(x[i]));
      cursor.setAttribute("visibility", "visible");
      dica.hidden = false;
      const valores = series.map(
        (q) => `<br><i style="background:${q.cor}"></i>${q.nome}: <b>${formato(q.y[i])}</b>`,
      );
      dica.innerHTML = `${rotuloX}: <b>${curto(x[i])}</b>${valores.join("")}`;
      posicionar(dica, px(x[i]), e.clientY - r.top, L);
    };
    caixa.onpointerleave = () => {
      dica.hidden = true;
      cursor.setAttribute("visibility", "hidden");
    };
  };
}

export function tabela(caixa, cabecalho, filas) {
  const fila = (tag, valores) =>
    `<tr>${valores.map((v) => `<${tag}>${v}</${tag}>`).join("")}</tr>`;
  caixa.innerHTML = `<table><thead>${fila("th", cabecalho)}</thead><tbody>${filas.map((f) => fila("td", f)).join("")}</tbody></table>`;
}
