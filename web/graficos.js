// Desenha o mapa, a faixa de cores e os gráficos a partir de dados.json. Nenhuma conta de cor é
// feita aqui: as distâncias já vêm calculadas pelo pacote em Python.

const $ = (id) => document.getElementById(id);
const numero = (v, casas = 0) =>
  v.toLocaleString("pt-BR", {
    minimumFractionDigits: casas,
    maximumFractionDigits: casas,
    useGrouping: "always",
  });
const curto = (v) => v.toLocaleString("pt-BR", { useGrouping: "always" });
const porcento = (v) => `${numero(v * 100)}%`;

function preparar(canvas) {
  const escala = window.devicePixelRatio || 1;
  const { width, height } = canvas.getBoundingClientRect();
  canvas.width = Math.round(width * escala);
  canvas.height = Math.round(height * escala);
  const ctx = canvas.getContext("2d");
  ctx.scale(escala, escala);
  return [ctx, width, height];
}

function desenharFaixa(pontos) {
  const [ctx, largura, altura] = preparar($("faixa"));
  const vivas = pontos
    .filter((p) => Math.hypot(p[2], p[3]) > 12)
    .sort((p, q) => Math.atan2(p[3], p[2]) - Math.atan2(q[3], q[2]));
  const passo = vivas.length / Math.ceil(largura / 7);
  for (let i = 0, x = 0; x < largura; i += passo, x += 7) {
    ctx.fillStyle = vivas[Math.min(Math.floor(i), vivas.length - 1)][1];
    ctx.fillRect(x, 0, 7.5, altura);
  }
}

function posicionar(dica, x, y, largura) {
  const w = dica.offsetWidth;
  const esquerda = x + 14 + w > largura ? Math.max(0, x - w - 14) : x + 14;
  dica.style.transform = `translate(${esquerda}px, ${Math.max(0, y - 30)}px)`;
}

function mapa(dados) {
  const canvas = $("pontos");
  const dica = $("dica-mapa");
  const alcance = 88; // quanto de a* e b* cabe do centro até a borda
  let posicoes = [];

  function desenhar() {
    const i = Number($("limite").value);
    const sobra = (p) => (p[5] >> i) & 1;
    const [ctx, largura, altura] = preparar(canvas);
    const escala = Math.min(largura, altura) / 2 / alcance;
    const cx = largura / 2;
    const cy = altura / 2;
    ctx.strokeStyle = "#e2e2e2";
    ctx.beginPath();
    ctx.moveTo(0, cy);
    ctx.lineTo(largura, cy);
    ctx.moveTo(cx, 0);
    ctx.lineTo(cx, altura);
    ctx.stroke();

    posicoes = dados.pontos.map((p) => [cx + p[2] * escala, cy - p[3] * escala, p]);
    ctx.globalAlpha = 0.55;
    for (const [x, y, p] of posicoes) {
      if (!sobra(p)) continue;
      ctx.strokeStyle = p[1];
      ctx.beginPath();
      ctx.arc(x, y, 3, 0, 7);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.strokeStyle = "rgba(0,0,0,.22)";
    for (const [x, y, p] of posicoes) {
      if (sobra(p)) continue;
      ctx.fillStyle = p[1];
      ctx.beginPath();
      ctx.arc(x, y, 4, 0, 7);
      ctx.fill();
      ctx.stroke();
    }

    ctx.fillStyle = "#5c5c5c";
    ctx.font = '13px "Instrument Sans", sans-serif';
    ctx.fillText("verde", 2, cy - 7);
    ctx.fillText("amarelo", cx + 7, 13);
    ctx.fillText("azul", cx + 7, altura - 5);
    ctx.textAlign = "right";
    ctx.fillText("rosa", largura - 2, cy - 7);

    const n = dados.pontos.length;
    const limite = curto(dados.limites[i]);
    $("limite-valor").textContent = limite;
    $("limite").setAttribute("aria-valuetext", limite);
    $("n-irma").textContent = porcento(dados.com_irma[i] / n);
    $("n-sobram").textContent = porcento(dados.sobram[i] / n);
  }

  canvas.addEventListener("pointermove", (e) => {
    const r = canvas.getBoundingClientRect();
    const x = e.clientX - r.left;
    const y = e.clientY - r.top;
    let melhor = null;
    let menor = 14;
    for (const q of posicoes) {
      const d = Math.hypot(q[0] - x, q[1] - y);
      if (d < menor) [menor, melhor] = [d, q];
    }
    dica.hidden = !melhor;
    if (!melhor) return;
    const [nome, hex, , , irma] = melhor[2];
    dica.innerHTML = `<i style="background:${hex}"></i><b>${nome}</b><br>a mais parecida está a ${numero(irma, 2)}`;
    posicionar(dica, melhor[0], melhor[1], r.width);
  });
  canvas.addEventListener("pointerleave", () => (dica.hidden = true));
  $("limite").addEventListener("input", desenhar);
  return desenhar;
}

// Gráfico de linhas com o nome no fim de cada uma, cursor vertical e dica com os valores.
function linhas(caixa, { x, series, marcasX, marcasY, rotuloX }) {
  return function desenhar() {
    const L = caixa.clientWidth;
    const A = caixa.clientHeight;
    const m = { e: 46, d: 108, t: 10, b: 42 };
    const minX = x[0];
    const maxX = x[x.length - 1];
    const maxY = marcasY[marcasY.length - 1];
    const px = (v) => m.e + ((v - minX) / (maxX - minX)) * (L - m.e - m.d);
    const py = (v) => A - m.b - (v / maxY) * (A - m.t - m.b);
    let s = "";
    for (const v of marcasY) {
      s += `<line x1="${m.e}" x2="${L - m.d}" y1="${py(v)}" y2="${py(v)}" stroke="var(--grade)"/>`;
      s += `<text x="${m.e - 8}" y="${py(v) + 4}" text-anchor="end">${numero(v)}</text>`;
    }
    const apertado = (L - m.e - m.d) / marcasX.length < 48;
    for (const v of marcasX.filter((_, i) => !apertado || i % 2))
      s += `<text x="${px(v)}" y="${A - m.b + 19}" text-anchor="middle">${numero(v)}</text>`;
    s += `<text x="${(m.e + L - m.d) / 2}" y="${A - 3}" text-anchor="middle">${rotuloX}</text>`;
    for (const { nome, cor, y, ajuste = 0 } of series) {
      const fim = y[y.length - 1];
      const caminho = y.map((v, i) => `${px(x[i]).toFixed(1)},${py(v).toFixed(1)}`).join("L");
      s += `<path d="M${caminho}" fill="none" stroke="${cor}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      s += `<circle cx="${px(maxX)}" cy="${py(fim)}" r="5" fill="${cor}" stroke="#fff" stroke-width="2"/>`;
      s += `<text class="nome" x="${px(maxX) + 11}" y="${py(fim) + 4 + ajuste}">${nome}</text>`;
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
        (q) => `<br><i style="background:${q.cor}"></i>${q.nome}: <b>${numero(q.y[i])}</b>`,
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

function tabela(caixa, cabecalho, filas) {
  const fila = (tag, valores) =>
    `<tr>${valores.map((v) => `<${tag}>${v}</${tag}>`).join("")}</tr>`;
  caixa.innerHTML = `<table><thead>${fila("th", cabecalho)}</thead><tbody>${filas.map((f) => fila("td", f)).join("")}</tbody></table>`;
}

fetch("dados.json")
  .then((r) => r.json())
  .then((dados) => {
    const total = dados.acumulo.length;
    // Um ponto a cada 25 pedidos basta para a curva e deixa a dica leve.
    const pedidos = Array.from({ length: Math.ceil(total / 25) }, (_, i) => i * 25 + 1);
    if (pedidos[pedidos.length - 1] !== total) pedidos.push(total);
    const conferidos = pedidos.map((p) => dados.acumulo[p - 1]);
    const marcasY = [0, 500, 1000, 1500, 2000, 2500];
    const desenhos = [
      () => desenharFaixa(dados.pontos),
      mapa(dados),
      linhas($("g-limite"), {
        x: dados.limites,
        series: [
          { nome: "têm irmã", cor: "var(--serie-1)", y: dados.com_irma, ajuste: -5 },
          { nome: "sobram", cor: "var(--serie-2)", y: dados.sobram, ajuste: 5 },
        ],
        marcasX: [1, 2, 3, 4, 5],
        marcasY,
        rotuloX: "Limite de ΔE",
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
    ];
    const tudo = () => desenhos.forEach((d) => d());
    tudo();
    document.fonts?.ready.then(tudo);
    let espera;
    let largura = innerWidth;
    addEventListener("resize", () => {
      if (innerWidth === largura) return; // no celular, a barra do navegador muda só a altura
      largura = innerWidth;
      clearTimeout(espera);
      espera = setTimeout(tudo, 120);
    });

    tabela(
      $("t-limite"),
      ["Limite", "Têm irmã", "Sobram"],
      dados.limites.map((l, i) => [curto(l), numero(dados.com_irma[i]), numero(dados.sobram[i])]),
    );
    tabela(
      $("t-acumulo"),
      ["Cores pedidas", "Catálogo conferindo"],
      pedidos
        .map((p, i) => [numero(p), numero(conferidos[i])])
        .filter((_, i) => i % 8 === 0 || i === pedidos.length - 1),
    );
  })
  .catch((erro) => console.error("Não consegui desenhar os gráficos:", erro));
