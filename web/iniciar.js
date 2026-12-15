// Carrega o Python no navegador (Pyodide), entrega a ele o pacote matiz e o catálogo e passa o
// controle para web/interface.py.

const PASTA = "/home/pyodide/matiz-web";

async function iniciar() {
  const [pyodide, arquivos] = await Promise.all([
    loadPyodide(),
    fetch("arquivos.json").then((r) => r.json()),
  ]);
  const [textos] = await Promise.all([
    Promise.all(arquivos.map((a) => fetch(a).then((r) => r.text()))),
    pyodide.loadPackage("numpy"),
  ]);
  arquivos.forEach((caminho, i) => {
    const destino = `${PASTA}/${caminho}`;
    pyodide.FS.mkdirTree(destino.slice(0, destino.lastIndexOf("/")));
    pyodide.FS.writeFile(destino, textos[i]);
  });
  await pyodide.runPythonAsync(`
import sys
sys.path.insert(0, "${PASTA}")
import interface
interface.iniciar("${PASTA}/catalogo.csv")
`);
}

iniciar().catch((erro) => {
  console.error(erro);
  const aviso = "Não consegui carregar o Python. Recarregue a página para tentar de novo.";
  document.getElementById("jogo-texto").textContent = aviso;
  document.getElementById("parecer").textContent = aviso;
});
