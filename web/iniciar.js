// Carrega o Python no navegador (Pyodide), entrega a ele o pacote matiz e passa o controle para o
// módulo que a página indica em data-python.

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/pyodide.mjs";
const PASTA = "/home/pyodide/matiz-web";

async function baixarArquivos() {
  const arquivos = await fetch("arquivos.json").then((r) => r.json());
  const textos = await Promise.all(arquivos.map((a) => fetch(a).then((r) => r.text())));
  return [arquivos, textos];
}

// Tudo é baixado ao mesmo tempo, e a página já responde enquanto isso.
async function iniciar() {
  const [pyodide, [arquivos, textos]] = await Promise.all([
    import(PYODIDE).then(({ loadPyodide }) => loadPyodide({ packages: ["numpy"] })),
    baixarArquivos(),
  ]);
  arquivos.forEach((caminho, i) => {
    const destino = `${PASTA}/${caminho}`;
    pyodide.FS.mkdirTree(destino.slice(0, destino.lastIndexOf("/")));
    pyodide.FS.writeFile(destino, textos[i]);
  });
  pyodide.runPython(`import sys; sys.path.insert(0, "${PASTA}")`);
  const modulo = pyodide.pyimport(document.body.dataset.python);
  modulo.iniciar(`${PASTA}/catalogo.csv`);
  return modulo;
}

window.pythonPronto = iniciar();
window.pythonPronto.catch((erro) => {
  console.error(erro);
  for (const aviso of document.querySelectorAll("[data-aviso]"))
    aviso.textContent = "Não consegui carregar o Python. Recarregue a página para tentar de novo.";
});
