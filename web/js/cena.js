// O modelo de cena: diz o que é cada pixel da foto (parede, piso, prédio, céu...). Foi treinado
// para o Matiz e roda no próprio aparelho. As cores são medidas em Python: daqui saem só os mapas.

// Versão fixa: o arquivo guardado no aparelho vale para sempre.
const ORT = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.23.2/dist";
const LADO = 512; // maior lado da imagem que a rede vê, como no treino

let rede = null;
let carregando = null;

async function baixar() {
  const ort = await import(`${ORT}/ort.wasm.min.mjs`);
  ort.env.wasm.wasmPaths = `${ORT}/`;
  ort.env.logLevel = "error"; // sem os avisos de rotina no console
  ort.env.wasm.numThreads = 1; // mais de um exigiria um isolamento que o GitHub Pages não dá
  const sessao = await ort.InferenceSession.create("cena.onnx", { executionProviders: ["wasm"] });
  return { ort, sessao };
}

// Pode ser chamada várias vezes: só baixa uma. Se falhar, a próxima tenta de novo.
export async function carregarCena() {
  carregando ??= baixar();
  try {
    rede = await carregando;
  } catch (erro) {
    carregando = null;
    throw erro;
  }
}

export const cenaPronta = () => Boolean(rede);

// Devolve, para cada pixel da imagem reduzida, o grupo e a certeza da rede (de 0 a 255).
export async function lerCena(quadro) {
  const escala = Math.min(1, LADO / Math.max(quadro.width, quadro.height));
  const tela = document.createElement("canvas");
  tela.width = Math.round(quadro.width * escala);
  tela.height = Math.round(quadro.height * escala);
  const pincel = tela.getContext("2d", { willReadFrequently: true });
  pincel.drawImage(quadro, 0, 0, tela.width, tela.height);
  const pixels = new Uint8Array(pincel.getImageData(0, 0, tela.width, tela.height).data.buffer);
  const entrada = new rede.ort.Tensor("uint8", pixels, [1, tela.height, tela.width, 4]);
  const { grupo, certeza } = await rede.sessao.run({ rgba: entrada });
  return { grupo: grupo.data, certeza: certeza.data, largura: tela.width, altura: tela.height };
}
