// A visão: reconhece objetos e recorta o que foi tocado. Os modelos rodam no próprio aparelho.
// As cores são medidas em Python: daqui sai só o contorno.

// Versão fixa de propósito: as mais novas trazem um registro de uso do Google.
const MEDIAPIPE = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21";
const MODELOS = "https://storage.googleapis.com/mediapipe-models";
const NOMES = {
  chair: "Cadeira", couch: "Sofá", "potted plant": "Planta", bed: "Cama", "dining table": "Mesa",
  toilet: "Vaso sanitário", tv: "Televisão", laptop: "Notebook", mouse: "Mouse", remote: "Controle",
  keyboard: "Teclado", "cell phone": "Celular", microwave: "Micro-ondas", oven: "Forno",
  toaster: "Torradeira", sink: "Pia", refrigerator: "Geladeira", book: "Livro", clock: "Relógio",
  vase: "Vaso", scissors: "Tesoura", "teddy bear": "Urso de pelúcia", "hair drier": "Secador",
  toothbrush: "Escova de dentes", bottle: "Garrafa", "wine glass": "Taça", cup: "Xícara",
  fork: "Garfo", knife: "Faca", spoon: "Colher", bowl: "Tigela", banana: "Banana", apple: "Maçã",
  sandwich: "Sanduíche", orange: "Laranja", broccoli: "Brócolis", carrot: "Cenoura", pizza: "Pizza",
  donut: "Rosquinha", cake: "Bolo", backpack: "Mochila", umbrella: "Guarda-chuva", handbag: "Bolsa",
  tie: "Gravata", suitcase: "Mala", bench: "Banco", cat: "Gato", dog: "Cachorro", bird: "Pássaro",
  bicycle: "Bicicleta", car: "Carro", motorcycle: "Moto", "sports ball": "Bola",
};

let modelos = null;
let carregando = null;

async function baixar() {
  const { FilesetResolver, ObjectDetector, InteractiveSegmenter } = await import(
    `${MEDIAPIPE}/vision_bundle.mjs`
  );
  const arquivos = await FilesetResolver.forVisionTasks(`${MEDIAPIPE}/wasm`);
  // Um pode falhar sem derrubar o outro: nem todo celular aguenta os dois.
  const [detector, recortador] = await Promise.allSettled([
    ObjectDetector.createFromOptions(arquivos, {
      baseOptions: {
        modelAssetPath: `${MODELOS}/object_detector/efficientdet_lite0/int8/1/efficientdet_lite0.tflite`,
      },
      runningMode: "IMAGE",
      scoreThreshold: 0.35,
      maxResults: 8,
      categoryDenylist: ["person"],
    }),
    InteractiveSegmenter.createFromOptions(arquivos, {
      baseOptions: {
        modelAssetPath: `${MODELOS}/interactive_segmenter/magic_touch/float32/1/magic_touch.tflite`,
      },
      outputCategoryMask: true,
      outputConfidenceMasks: false,
    }),
  ]);
  for (const r of [detector, recortador]) if (r.reason) console.error(r.reason);
  if (!detector.value && !recortador.value) throw new Error("nenhum modelo carregou");
  return { detector: detector.value, recortador: recortador.value };
}

// Pode ser chamada várias vezes: só baixa uma. Se falhar, a próxima tenta de novo.
export async function carregarVisao() {
  carregando ??= baixar();
  try {
    modelos = await carregando;
  } catch (erro) {
    carregando = null;
    throw erro;
  }
}

export const visaoPronta = () => Boolean(modelos);

export function reconhecer(quadro) {
  if (!modelos?.detector) return [];
  return modelos.detector.detect(quadro).detections.map((d) => {
    const { originX: x, originY: y, width: w, height: h } = d.boundingBox;
    return { x, y, w, h, nome: NOMES[d.categories[0].categoryName] ?? "" };
  });
}

// Com marcas sobrepostas, vale o menor objeto: a xícara, e não a mesa embaixo dela.
export function objetoEm(achados, x, y) {
  return achados
    .filter((a) => x >= a.x && x <= a.x + a.w && y >= a.y && y <= a.y + a.h)
    .sort((a, b) => a.w * a.h - b.w * b.h)[0];
}

function contorno(quadro, x, y) {
  const { width: W, height: H } = quadro;
  const dentro = new Uint8Array(W * H);
  modelos.recortador.segment(quadro, { keypoint: { x: x / W, y: y / H } }, (resultado) => {
    const mascara = resultado.categoryMask.getAsUint8Array();
    const objeto = mascara[Math.round(y) * W + Math.round(x)];
    for (let i = 0; i < mascara.length; i++) dentro[i] = mascara[i] === objeto ? 1 : 0;
  });
  return dentro;
}

// Um mapa com 1 em cada pixel do objeto tocado. `exato` diz se deu para achar o contorno; sem ele,
// vale a área marcada em volta do objeto. Sem contorno nem marca, devolve null.
export function recortar(quadro, x, y, objeto) {
  const { width: W, height: H } = quadro;
  let dentro = null;
  try {
    if (modelos?.recortador) dentro = contorno(quadro, x, y);
  } catch (erro) {
    console.error(erro);
  }
  const exato = Boolean(dentro);
  if (!dentro && !objeto) return null;
  dentro ??= new Uint8Array(W * H).fill(1);
  if (objeto)
    for (let i = 0; i < dentro.length; i++) {
      const px = i % W;
      const py = (i - px) / W;
      const cabe =
        px >= objeto.x && px <= objeto.x + objeto.w && py >= objeto.y && py <= objeto.y + objeto.h;
      if (!cabe) dentro[i] = 0;
    }
  return dentro.reduce((soma, v) => soma + v, 0) < 60 ? null : { dentro, exato };
}
