// O processo do Python. Baixa tudo, abre a ponte e atende um pedido por vez, na ordem em que chegam.
// Os pedidos feitos antes de ele ficar pronto esperam na fila, sem se perder.

import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/pyodide.mjs";

const RAIZ = new URL("..", import.meta.url);
const PASTA = "/home/pyodide/matiz-web";

async function baixarArquivos() {
  const buscar = async (caminho) => {
    const r = await fetch(new URL(caminho, RAIZ));
    if (!r.ok) throw new Error(`${caminho}: ${r.status}`);
    return r;
  };
  const nomes = await (await buscar("arquivos.json")).json();
  return Promise.all(nomes.map(async (n) => [n, await (await buscar(n)).text()]));
}

async function abrir() {
  const [pyodide, arquivos] = await Promise.all([
    loadPyodide({ packages: ["numpy"] }),
    baixarArquivos(),
  ]);
  for (const [caminho, texto] of arquivos) {
    const destino = `${PASTA}/${caminho}`;
    pyodide.FS.mkdirTree(destino.slice(0, destino.lastIndexOf("/")));
    pyodide.FS.writeFile(destino, texto);
  }
  pyodide.runPython(`import sys; sys.path.insert(0, "${PASTA}")`);
  return pyodide.pyimport("ponte").abrir(`${PASTA}/catalogo.csv`);
}

const ponte = abrir();
ponte.then(
  () => postMessage({ estado: "pronto" }),
  (erro) => postMessage({ estado: "falhou", erro: String(erro) }),
);

onmessage = async ({ data: { id, acao, valores } }) => {
  try {
    const resposta = (await ponte)(acao, ...valores);
    if (typeof resposta === "string") return postMessage({ id, resposta: JSON.parse(resposta) });
    const bytes = resposta.toJs();
    resposta.destroy();
    postMessage({ id, resposta: bytes }, [bytes.buffer]);
  } catch (erro) {
    postMessage({ id, erro: String(erro) });
  }
};
