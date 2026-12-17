export const $ = (id) => document.getElementById(id);

export const numero = (v, casas = 0) =>
  v.toLocaleString("pt-BR", {
    minimumFractionDigits: casas,
    maximumFractionDigits: casas,
    useGrouping: "always",
  });

export const limpar = (texto) =>
  texto.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// Ajusta o canvas à tela e devolve o pincel já em pixels da página.
export function preparar(canvas) {
  const escala = Math.min(window.devicePixelRatio || 1, 2);
  const { clientWidth: largura, clientHeight: altura } = canvas;
  const [w, h] = [Math.round(largura * escala), Math.round(altura * escala)];
  if (canvas.width !== w || canvas.height !== h) [canvas.width, canvas.height] = [w, h];
  const ctx = canvas.getContext("2d");
  ctx.setTransform(escala, 0, 0, escala, 0, 0);
  ctx.clearRect(0, 0, largura, altura);
  return [ctx, largura, altura];
}

export const semMovimento = matchMedia("(prefers-reduced-motion: reduce)");

// O limite que a pessoa mediu no teste vale para o site todo.
const CHAVE = "matiz-limite";

export function lerLimite() {
  try {
    return Number(localStorage.getItem(CHAVE)) || null;
  } catch {
    return null; // navegação privada pode bloquear
  }
}

export function gravarLimite(valor) {
  try {
    localStorage.setItem(CHAVE, valor);
  } catch {
    // sem guardar, o limite vale só nesta visita
  }
}

// Guarda o site no aparelho, para as próximas visitas. Sem isso, ele funciona igual, só que pela rede.
navigator.serviceWorker
  ?.register(new URL("../sw.js", import.meta.url))
  .catch((erro) => console.warn("O site não ficou guardado no aparelho:", erro));
