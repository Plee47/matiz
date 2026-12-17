// O teste do olho: quatro quadros, um diferente. Quem escolhe a próxima pergunta é o Python.

import { pedir, pronto } from "./python.js";
import { $, gravarLimite, numero, semMovimento } from "./util.js";

const esperar = (ms) => new Promise((certo) => setTimeout(certo, ms));

function curva({ limiares, curva: peso, faixa, acabou }, L) {
  const [A, base] = [132, 104];
  const topo = Math.max(...peso);
  const px = (v) => (Math.log(v / limiares[0]) / Math.log(limiares.at(-1) / limiares[0])) * L;
  const pontos = peso.map(
    (p, i) => `${px(limiares[i]).toFixed(1)},${(base - (p / topo) * 90).toFixed(1)}`,
  );
  const marcas = ["0,5", "1", "2", "4", "8"]
    .map((t) => {
      const x = px(Number(t.replace(",", ".")));
      return `<text x="${x}" y="${base + 20}" text-anchor="middle">${t}</text>`;
    })
    .join("");
  const [baixo, meio, alto] = faixa;
  const descricao = `Limite mais provável: ${numero(meio, 1)}, entre ${numero(baixo, 1)} e ${numero(alto, 1)}`;
  const centro = acabou
    ? `<line x1="${px(meio)}" x2="${px(meio)}" y1="8" y2="${base}" stroke="var(--tinta)" stroke-width="3"/>`
    : "";
  return (
    `<svg viewBox="0 0 ${L} ${A}" role="img" aria-label="${descricao}">` +
    `<rect x="${px(baixo)}" y="8" width="${px(alto) - px(baixo)}" height="${base - 8}" fill="var(--fundo)"/>` +
    `<path d="M0,${base}L${pontos.join("L")}L${L},${base}Z" fill="var(--cinza-medio)"/>` +
    `${centro}<line x1="0" x2="${L}" y1="${base}" y2="${base}" stroke="var(--tinta)"/>${marcas}</svg>`
  );
}

export async function montarOlho({ aoTerminar, quantas, total }) {
  const quadros = [...$("quadros").children];
  const acertos = [];
  let estado;

  function pintarAndamento() {
    $("olho-passos").innerHTML = Array.from({ length: estado.total }, (_, i) => {
      const classe = i >= acertos.length ? "" : acertos[i] ? "certo" : "errado";
      return `<i class="${classe}"></i>`;
    }).join("");
    $("olho-curva").innerHTML = curva(estado, $("olho-curva").clientWidth);
  }

  function mostrar() {
    quadros.forEach((q, i) => {
      q.style.background = estado.cores[i];
      q.className = "";
      q.disabled = false;
    });
    $("olho-estado").textContent = estado.feitas
      ? `Pergunta ${estado.feitas + 1} de ${estado.total}. Na dúvida, chute.`
      : `São ${estado.total} perguntas, e cada resposta escolhe a próxima. Na dúvida, chute.`;
    pintarAndamento();
  }

  async function comecar() {
    acertos.length = 0;
    $("olho-titulo").textContent = "Ache a diferente";
    $("olho-acoes").hidden = true;
    estado = await pedir("teste_comecar");
    mostrar();
  }

  async function responder(i) {
    quadros.forEach((q) => (q.disabled = true));
    estado = await pedir("teste_responder", i);
    acertos.push(estado.acertou);
    quadros[estado.era].classList.add("era");
    if (!estado.acertou) quadros[i].classList.add("errada");
    $("olho-estado").textContent =
      `${estado.acertou ? "Isso." : "Era a outra."} A diferença era de ${numero(estado.delta, 1)}.`;
    pintarAndamento();
    await esperar(estado.acertou ? 600 : 1100);
    if (estado.acabou) terminar();
    else mostrar();
  }

  function terminar() {
    const [baixo, meio, alto] = estado.faixa;
    gravarLimite(meio.toFixed(2));
    $("olho-titulo").textContent = `O seu limite é ${numero(meio, 1)}`;
    $("olho-estado").textContent =
      `Deve estar entre ${numero(baixo, 1)} e ${numero(alto, 1)}, nesta tela e nesta luz. ` +
      `Para o seu olho, ${numero(quantas(meio))} cores bastariam no lugar das ${numero(total)}.`;
    $("olho-acoes").hidden = false;
  }

  quadros.forEach((q, i) => q.addEventListener("click", () => responder(i)));
  $("de-novo").addEventListener("click", comecar);
  $("aplicar").addEventListener("click", () => {
    const direto = semMovimento.matches;
    $("espaco").scrollIntoView({ behavior: direto ? "auto" : "smooth" });
    // Espera a página chegar lá, para a pessoa ver as cores se juntando.
    setTimeout(() => aoTerminar(estado.faixa[1]), direto ? 0 : 700);
  });

  try {
    await pronto;
    await comecar();
  } catch {
    $("olho-estado").textContent =
      "Não consegui carregar o teste. Confira a conexão e recarregue a página.";
  }
}
