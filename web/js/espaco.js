// O catálogo em três dimensões (CIELAB). As fusões já vêm calculadas pelo Python para cada limite:
// aqui elas só viram movimento, com cada cor que sobra voando para dentro da que fica.

import { $, lerLimite, limpar, numero, preparar, semMovimento } from "./util.js";

const DURACAO = 620;
const EIXOS = [
  [[0, -60, 0], [0, 60, 0], "escuro", "claro"],
  [[-68, 0, 0], [78, 0, 0], "verde", "vermelho"],
  [[0, 0, -68], [0, 0, 84], "azul", "amarelo"],
];
const suave = (t) => 1 - (1 - t) ** 3;

export function montarEspaco({ cores, mudancas, passo }) {
  const canvas = $("nuvem");
  const controle = $("limite");
  const maximo = Number(controle.max);
  const n = cores.length;
  // No desenho: x é a* (verde a vermelho), y é L* (escuro a claro) e z é b* (azul a amarelo).
  const casa = cores.map(([, , , l, a, b]) => [a, (l - 52) * 1.15, b]);
  const pos = casa.map((p) => [...p]);
  const raio = new Float32Array(n).fill(1);
  let destino = destinos(0);
  let grupo = new Int32Array(n).fill(1);
  let saida = null; // posições e raios no começo do movimento
  let inicio = 0;
  let giro = -0.62;
  let inclina = 0.2;
  let escolhida = -1;
  let naTela = [];
  let visivel = false;
  let pedido = 0;
  let arrasto = null;
  let anterior = 0;

  const degrau = (valor) => Math.min(maximo, Math.round(valor / passo));

  function destinos(indice) {
    return mudancas.map((lista, i) => lista.findLast(([k]) => k <= indice)?.[1] ?? i);
  }

  const quantas = (valor) => destinos(degrau(valor)).filter((d, i) => d === i).length;

  function irPara(indice) {
    saida = { pos: pos.map((p) => [...p]), raio: Float32Array.from(raio) };
    inicio = semMovimento.matches ? -1e9 : performance.now();
    destino = destinos(indice);
    grupo = new Int32Array(n);
    for (const d of destino) grupo[d]++;
    const limite = numero(indice * passo, 1);
    $("bastam").textContent = numero(destino.filter((d, i) => d === i).length);
    $("limite-valor").textContent = limite;
    controle.setAttribute("aria-valuetext", limite);
    if (escolhida >= 0) mostrarFicha(escolhida);
    acordar();
  }

  function mover(agora) {
    if (!saida) return;
    const t = Math.min(1, Math.max(0, (agora - inicio) / DURACAO));
    const e = suave(t);
    for (let i = 0; i < n; i++) {
      const alvo = casa[destino[i]];
      for (let k = 0; k < 3; k++) pos[i][k] = saida.pos[i][k] + (alvo[k] - saida.pos[i][k]) * e;
      const r = destino[i] === i ? Math.cbrt(grupo[i]) : 0.75;
      raio[i] = saida.raio[i] + (r - saida.raio[i]) * e;
    }
    if (t >= 1) saida = null;
  }

  function desenhar(agora) {
    pedido = 0;
    if (!visivel) return;
    mover(agora);
    const passado = Math.min(50, agora - anterior);
    anterior = agora;
    const parado = semMovimento.matches || arrasto || escolhida >= 0;
    if (!parado) giro += passado * 0.00009;

    const [ctx, L, A] = preparar(canvas);
    const estreito = innerWidth <= 900;
    const cx = estreito ? L / 2 : L * 0.7;
    const cy = A * (estreito ? 0.5 : 0.53);
    const escala = Math.min(L / (estreito ? 165 : 235), A / 142);
    const [cg, sg, ci, si] = [Math.cos(giro), Math.sin(giro), Math.cos(inclina), Math.sin(inclina)];
    const projetar = ([x, y, z]) => {
      const x1 = x * cg + z * sg;
      const z1 = -x * sg + z * cg;
      const z2 = y * si + z1 * ci;
      const f = 340 / (340 - z2);
      return [cx + x1 * escala * f, cy - (y * ci - z1 * si) * escala * f, z2, f];
    };

    ctx.lineWidth = 1;
    ctx.strokeStyle = "#c4c4c4";
    const nomes = [];
    for (const [a, b, de, ate] of EIXOS) {
      const [p, q] = [projetar(a), projetar(b)];
      ctx.beginPath();
      ctx.moveTo(p[0], p[1]);
      ctx.lineTo(q[0], q[1]);
      ctx.stroke();
      nomes.push([de, p, q], [ate, q, p]);
    }

    naTela = [];
    for (let i = 0; i < n; i++) {
      if (destino[i] !== i && !saida) continue; // já entrou na que fica
      const [x, y, z, f] = projetar(pos[i]);
      naTela.push([x, y, z, Math.max(1.2, raio[i] * f * escala * 0.82), i]);
    }
    naTela.sort((a, b) => a[2] - b[2]);
    ctx.strokeStyle = "rgb(0 0 0 / 0.2)";
    for (const [x, y, z, r, i] of naTela) {
      ctx.globalAlpha = Math.min(1, 0.62 + (z + 70) / 180); // o fundo esmaece
      ctx.fillStyle = cores[i][2];
      ctx.beginPath();
      ctx.arc(x, y, r, 0, 7);
      ctx.fill();
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    ctx.font = '500 14px "Atkinson Hyperlegible Next", sans-serif';
    ctx.textAlign = "center";
    ctx.lineWidth = 4;
    ctx.strokeStyle = "#f0f0f0";
    ctx.fillStyle = "#595959";
    for (const [nome, p, q] of nomes) {
      const d = Math.hypot(p[0] - q[0], p[1] - q[1]) || 1;
      const meia = ctx.measureText(nome).width / 2 + 4;
      const x = Math.max(meia, Math.min(L - meia, p[0] + ((p[0] - q[0]) / d) * 30));
      const y = p[1] + ((p[1] - q[1]) / d) * 14 + 5;
      ctx.strokeText(nome, x, y);
      ctx.fillText(nome, x, y);
    }

    if (escolhida >= 0) {
      const [x, y, , f] = projetar(pos[destino[escolhida]]);
      ctx.strokeStyle = "#171717";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(x, y, raio[destino[escolhida]] * f * escala * 0.82 + 6, 0, 7);
      ctx.stroke();
    }
    if (saida || !parado) acordar();
  }

  function acordar() {
    if (!pedido && visivel) pedido = requestAnimationFrame(desenhar);
  }

  function mostrarFicha(i) {
    escolhida = i;
    const fica = destino[i];
    const juntas = destino.flatMap((d, j) => (d === fica && j !== fica ? [j] : []));
    const [codigo, nome, hex] = cores[fica];
    const texto = juntas.length
      ? `Representa mais ${juntas.length === 1 ? "uma cor" : `${juntas.length} cores`}. Você vê a diferença?`
      : "Nenhuma outra está abaixo do limite. Esta precisa ficar.";
    const tiras = [fica, ...juntas.slice(0, 7)]
      .map((j) => `<i style="background:${cores[j][2]}"></i>`)
      .join("");
    $("ficha").innerHTML =
      `<button type="button" class="fechar" aria-label="Fechar">×</button><h3>${limpar(nome)}</h3>` +
      `<p class="leve codigo">${codigo} ${hex}</p><div class="tiras">${tiras}</div><p>${texto}</p>`;
    $("ficha").hidden = false;
    $("ficha").querySelector(".fechar").onclick = soltar;
    acordar();
  }

  function soltar() {
    escolhida = -1;
    $("ficha").hidden = true;
    acordar();
  }

  function tocar(x, y) {
    const distancia = (p) => Math.hypot(p[0] - x, p[1] - y);
    // Vale a bolinha mais à frente que contém o toque ou, se não houver, a mais próxima.
    const dentro = naTela.findLast((p) => distancia(p) <= p[3] + 2);
    const perto = naTela.reduce((m, p) => (distancia(p) < distancia(m) ? p : m));
    const alvo = dentro ?? (distancia(perto) < 18 ? perto : null);
    if (alvo) mostrarFicha(alvo[4]);
    else soltar();
  }

  canvas.addEventListener("pointerdown", (e) => {
    arrasto = { x: e.clientX, y: e.clientY, giro, inclina, andou: 0 };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!arrasto) return;
    const [dx, dy] = [e.clientX - arrasto.x, e.clientY - arrasto.y];
    arrasto.andou = Math.max(arrasto.andou, Math.hypot(dx, dy));
    giro = arrasto.giro + dx * 0.008;
    // No celular, o movimento vertical é da rolagem da página.
    if (e.pointerType === "mouse")
      inclina = Math.max(-0.5, Math.min(1.35, arrasto.inclina + dy * 0.006));
    acordar();
  });
  canvas.addEventListener("pointercancel", () => {
    arrasto = null;
    acordar();
  });
  canvas.addEventListener("pointerup", (e) => {
    const foiToque = arrasto && arrasto.andou < 7;
    arrasto = null;
    if (foiToque) {
      const r = canvas.getBoundingClientRect();
      tocar(e.clientX - r.left, e.clientY - r.top);
    }
    acordar();
  });

  new IntersectionObserver(([e]) => {
    visivel = e.isIntersecting;
    anterior = performance.now();
    acordar();
  }).observe(canvas);
  addEventListener("resize", acordar);
  document.fonts?.ready.then(acordar);
  controle.addEventListener("input", () => irPara(Number(controle.value)));

  // Leva o catálogo ao limite medido no teste e marca onde ele fica no controle.
  function usar(valor) {
    const parte = Math.min(1, valor / passo / maximo);
    $("meu").style.left = `calc(8px + ${parte} * (100% - 16px))`; // 8 px: metade do botão
    $("meu").hidden = false;
    $("comando").classList.add("com-meu");
    controle.value = degrau(valor);
    irPara(degrau(valor));
  }

  const meu = lerLimite();
  if (meu) usar(meu);
  else irPara(Number(controle.value));
  return { usar, quantas };
}
