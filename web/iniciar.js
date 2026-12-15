// Carrega o Python no navegador (Pyodide), entrega a ele o pacote matiz e passa o controle para o
// módulo que a página indica em data-python.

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
