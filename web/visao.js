// A visão: abre a câmera, reconhece objetos e recorta o que foi tocado. Os modelos rodam no próprio
// aparelho. As cores são medidas em Python: daqui saem só os pixels do recorte.

// Versão fixa de propósito: as mais novas trazem um registro de uso do Google.
const MEDIAPIPE = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21";
const MODELOS = "https://storage.googleapis.com/mediapipe-models";
const LADO = 640; // maior lado do quadro analisado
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

const $ = (id) => document.getElementById(id);
const video = $("video");
const foto = $("foto");
const marcas = $("marcas");
const quadro = document.createElement("canvas");
const pincel = quadro.getContext("2d", { willReadFrequently: true });

let python;
let fonte = null;
let modo = "ponto";
let lado = "environment";
let achados = [];
let modelos = null;

const recado = (texto) => ($("recado").textContent = texto);

// Quadro e coordenadas

function tamanhoDaFonte() {
  return fonte === video
    ? [video.videoWidth, video.videoHeight]
    : [foto.naturalWidth, foto.naturalHeight];
}

function copiarQuadro() {
  const [w, h] = tamanhoDaFonte();
  if (!w) return false;
  const escala = Math.min(1, LADO / Math.max(w, h));
  quadro.width = Math.round(w * escala);
  quadro.height = Math.round(h * escala);
  pincel.drawImage(fonte, 0, 0, quadro.width, quadro.height);
  return true;
}

// A imagem cobre o visor (object-fit: cover), então parte dela fica fora da tela.
function encaixe() {
  const { width, height } = marcas.getBoundingClientRect();
  const escala = Math.max(width / quadro.width, height / quadro.height);
  return {
    escala,
    dx: (width - quadro.width * escala) / 2,
    dy: (height - quadro.height * escala) / 2,
    width,
    height,
  };
}

function disco(x, y) {
  const r = Math.max(3, Math.round(Math.min(quadro.width, quadro.height) * 0.015));
  const x0 = Math.max(0, Math.min(quadro.width - 2 * r, Math.round(x) - r));
  const y0 = Math.max(0, Math.min(quadro.height - 2 * r, Math.round(y) - r));
  const { data } = pincel.getImageData(x0, y0, 2 * r, 2 * r);
  return { pixels: semAlfa(data), caixa: [x0, y0, 2 * r, 2 * r] };
}

function semAlfa(data, dentro = null) {
  const saida = [];
  for (let i = 0; i < data.length / 4; i++)
    if (!dentro || dentro[i]) saida.push(data[4 * i], data[4 * i + 1], data[4 * i + 2]);
  return new Uint8Array(saida);
}

// Reconhecimento

async function carregarModelos() {
  const { FilesetResolver, ObjectDetector, InteractiveSegmenter } = await import(
    `${MEDIAPIPE}/vision_bundle.mjs`
  );
  const arquivos = await FilesetResolver.forVisionTasks(`${MEDIAPIPE}/wasm`);
  const [detector, recortador] = await Promise.all([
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
  return { detector, recortador };
}

function reconhecer() {
  achados = modelos.detector.detect(quadro).detections.map((d) => {
    const { originX: x, originY: y, width: w, height: h } = d.boundingBox;
    const nome = d.categories[0].categoryName;
    return { x, y, w, h, nome: NOMES[nome] ?? "" };
  });
}

function desenharMarcas() {
  const escalaTela = window.devicePixelRatio || 1;
  const { escala, dx, dy, width, height } = encaixe();
  marcas.width = width * escalaTela;
  marcas.height = height * escalaTela;
  if (modo !== "objeto") return;
  const ctx = marcas.getContext("2d");
  ctx.scale(escalaTela, escalaTela);
  ctx.font = '600 15px "Instrument Sans", sans-serif';
  for (const a of achados) {
    const x = Math.max(3, dx + a.x * escala);
    const y = Math.max(3, dy + a.y * escala);
    const w = Math.min(width - 3, dx + (a.x + a.w) * escala) - x;
    const h = Math.min(height - 3, dy + (a.y + a.h) * escala) - y;
    if (w < 8 || h < 8) continue;
    for (const [cor, grossura] of [["#191919", 5], ["#ffffff", 2]]) {
      ctx.strokeStyle = cor;
      ctx.lineWidth = grossura;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, 10);
      ctx.stroke();
    }
    if (!a.nome) continue;
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.roundRect(x + 6, y + 6, ctx.measureText(a.nome).width + 16, 26, 7);
    ctx.fill();
    ctx.fillStyle = "#191919";
    ctx.fillText(a.nome, x + 14, y + 24);
  }
}

// Com toques sobrepostos, vale o menor objeto: a xícara, e não a mesa embaixo dela.
function objetoEm(x, y) {
  return achados
    .filter((a) => x >= a.x && x <= a.x + a.w && y >= a.y && y <= a.y + a.h)
    .sort((a, b) => a.w * a.h - b.w * b.h)[0];
}

function recortar(x, y, limite) {
  const { width: W, height: H } = quadro;
  const dentro = new Uint8Array(W * H);
  modelos.recortador.segment(quadro, { keypoint: { x: x / W, y: y / H } }, (resultado) => {
    const mascara = resultado.categoryMask.getAsUint8Array();
    const objeto = mascara[Math.round(y) * W + Math.round(x)];
    for (let i = 0; i < mascara.length; i++) {
      const px = i % W;
      const py = (i - px) / W;
      const cabe =
        !limite ||
        (px >= limite.x && px <= limite.x + limite.w && py >= limite.y && py <= limite.y + limite.h);
      dentro[i] = mascara[i] === objeto && cabe ? 1 : 0;
    }
  });
  return dentro;
}

function miniatura([x, y, w, h], dentro = null) {
  const recorte = document.createElement("canvas");
  recorte.width = w;
  recorte.height = h;
  const ctx = recorte.getContext("2d");
  const imagem = pincel.getImageData(x, y, w, h);
  if (dentro)
    for (let i = 0; i < w * h; i++) {
      const px = x + (i % w);
      const py = y + Math.floor(i / w);
      if (!dentro[py * quadro.width + px]) imagem.data.set([119, 119, 119], 4 * i);
    }
  ctx.putImageData(imagem, 0, 0);
  const pequena = document.createElement("canvas");
  const escala = Math.min(1, 112 / Math.max(w, h));
  pequena.width = Math.max(1, Math.round(w * escala));
  pequena.height = Math.max(1, Math.round(h * escala));
  pequena.getContext("2d").drawImage(recorte, 0, 0, pequena.width, pequena.height);
  return pequena.toDataURL("image/jpeg", 0.8);
}

function caixaDe(dentro) {
  let [x0, y0, x1, y1] = [quadro.width, quadro.height, -1, -1];
  for (let i = 0; i < dentro.length; i++) {
    if (!dentro[i]) continue;
    const x = i % quadro.width;
    const y = (i - x) / quadro.width;
    [x0, y0, x1, y1] = [Math.min(x0, x), Math.min(y0, y), Math.max(x1, x), Math.max(y1, y)];
  }
  return [x0, y0, x1 - x0 + 1, y1 - y0 + 1];
}

// Toque

function tocar(evento) {
  if (!python || !fonte || !copiarQuadro()) return;
  const r = marcas.getBoundingClientRect();
  const { escala, dx, dy } = encaixe();
  const x = Math.max(0, Math.min(quadro.width - 1, (evento.clientX - r.left - dx) / escala));
  const y = Math.max(0, Math.min(quadro.height - 1, (evento.clientY - r.top - dy) / escala));
  if (modo === "objeto" && modelos) {
    const objeto = objetoEm(x, y);
    const dentro = recortar(x, y, objeto);
    const pixels = semAlfa(pincel.getImageData(0, 0, quadro.width, quadro.height).data, dentro);
    if (pixels.length >= 3 * 60) {
      python.capturar(pixels, objeto?.nome ?? "", miniatura(caixaDe(dentro), dentro), false);
      recado("");
      return;
    }
  }
  const ponto = disco(x, y);
  python.capturar(ponto.pixels, "", miniatura(ponto.caixa), true);
  recado("");
}

async function mudarModo(novo) {
  modo = novo;
  $("modo-ponto").setAttribute("aria-pressed", String(novo === "ponto"));
  $("modo-objeto").setAttribute("aria-pressed", String(novo === "objeto"));
  achados = [];
  if (novo === "ponto") {
    if (fonte) desenharMarcas();
    return recado("Toque em qualquer ponto para pegar a cor dele.");
  }
  if (!modelos) {
    recado("Carregando o reconhecimento de objetos. São uns 15 MB, só na primeira vez.");
    try {
      modelos = await carregarModelos();
    } catch (erro) {
      console.error(erro);
      mudarModo("ponto");
      return recado("Não consegui carregar o reconhecimento de objetos. O modo Ponto continua funcionando.");
    }
    if (modo !== "objeto") return;
  }
  recado("Toque num objeto, mesmo que ele não apareça marcado.");
}

// Fontes: câmera ou foto

async function abrirCamera() {
  pararCamera();
  try {
    const fluxo = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: lado, width: { ideal: 1280 }, height: { ideal: 960 } },
      audio: false,
    });
    video.srcObject = fluxo;
    await video.play();
    usar(video);
    const aparelhos = await navigator.mediaDevices.enumerateDevices();
    $("virar").hidden = aparelhos.filter((a) => a.kind === "videoinput").length < 2;
  } catch (erro) {
    console.error(erro);
    recado(
      erro.name === "NotAllowedError"
        ? "A câmera está bloqueada. Libere nas permissões do navegador ou use uma foto."
        : "Não encontrei uma câmera disponível. Você pode usar uma foto.",
    );
  }
}

function pararCamera() {
  video.srcObject?.getTracks().forEach((t) => t.stop());
  video.srcObject = null;
}

async function abrirFoto(evento) {
  const arquivo = evento.target.files[0];
  evento.target.value = "";
  if (!arquivo) return;
  URL.revokeObjectURL(foto.src);
  foto.src = URL.createObjectURL(arquivo);
  try {
    await foto.decode();
  } catch {
    return recado("Não consegui abrir essa imagem. Tente uma foto em JPG ou PNG.");
  }
  pararCamera();
  $("virar").hidden = true;
  usar(foto);
}

function usar(nova) {
  fonte = nova;
  video.hidden = nova !== video;
  foto.hidden = nova !== foto;
  $("entrada").hidden = true;
  $("comandos").hidden = false;
  $("mira").hidden = $("ao-vivo").hidden = false;
  soltarFolha();
  mudarModo(modo);
}

function soltarFolha() {
  python?.sem_folha();
  $("folha").setAttribute("aria-pressed", "false");
}

function ajustarFolha() {
  if ($("folha").getAttribute("aria-pressed") === "true") {
    soltarFolha();
    return recado("Ajuste de luz desligado.");
  }
  if (!python || !copiarQuadro()) return;
  const texto = python.folha(disco(quadro.width / 2, quadro.height / 2).pixels);
  $("folha").setAttribute("aria-pressed", String(texto.startsWith("Luz ajustada")));
  recado(texto);
}

// Laço: a cor da mira e, no modo Objeto, as marcas. Espera cada volta terminar antes da próxima,
// para não acumular trabalho num celular lento.
function volta() {
  if (fonte && python && !document.hidden && copiarQuadro()) {
    python.ao_vivo(disco(quadro.width / 2, quadro.height / 2).pixels);
    if (modo === "objeto" && modelos) reconhecer();
    desenharMarcas();
  }
  setTimeout(volta, 180);
}

marcas.addEventListener("click", tocar);
$("abrir").addEventListener("click", abrirCamera);
$("arquivo").addEventListener("change", abrirFoto);
$("arquivo-2").addEventListener("change", abrirFoto);
$("modo-ponto").addEventListener("click", () => mudarModo("ponto"));
$("modo-objeto").addEventListener("click", () => mudarModo("objeto"));
$("folha").addEventListener("click", ajustarFolha);
$("virar").addEventListener("click", () => {
  lado = lado === "environment" ? "user" : "environment";
  abrirCamera();
});

window.pythonPronto.then((modulo) => {
  python = modulo;
  if (fonte) mudarModo(modo);
  volta();
});
