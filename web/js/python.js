// Faz pedidos ao Python, que roda em outro processo: pedir("conferir", "#3366aa").

const processo = new Worker(new URL("calculo.js", import.meta.url), { type: "module" });
const esperando = new Map();
let ultimo = 0;
let avisar;

export const pronto = new Promise((certo, errado) => (avisar = { certo, errado }));
pronto.catch((erro) => console.error("O Python não abriu:", erro));

processo.onmessage = ({ data }) => {
  if (data.estado === "pronto") return avisar.certo();
  if (data.estado === "falhou") return avisar.errado(new Error(data.erro));
  const { certo, errado } = esperando.get(data.id);
  esperando.delete(data.id);
  if ("erro" in data) errado(new Error(data.erro));
  else certo(data.resposta);
};
// O próprio processo não abriu: sem rede para o Python, ou navegador antigo.
processo.onerror = (evento) => {
  const erro = new Error(evento.message || "o processo de cálculo não abriu");
  avisar.errado(erro);
  for (const { errado } of esperando.values()) errado(erro);
  esperando.clear();
};

export function pedir(acao, ...valores) {
  return new Promise((certo, errado) => {
    const id = ++ultimo;
    esperando.set(id, { certo, errado });
    processo.postMessage({ id, acao, valores });
  });
}
