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
let carregando = null;
let pythonFalhou = false;
let pendente = null; // o toque feito antes de o Python ficar pronto
let recortando = false;
let analisada = false; // a foto parada só precisa ser reconhecida uma vez

const recado = (texto) => ($("recado").textContent = texto);

// O que a pessoa pode fazer agora, conforme o que já carregou.
function orientar() {
  if (pythonFalhou)
    return recado("Não consegui carregar a medição de cores. Recarregue a página para tentar de novo.");
  if (modo === "objeto" && !modelos)
    return recado("Carregando o reconhecimento de objetos. São uns 15 MB, só na primeira vez.");
  if (pendente) return recado("Toque guardado. A cor aparece assim que a medição terminar de carregar.");
  if (!python)
    return recado("Preparando a medição. Na primeira vez pode levar meio minuto, mas você já pode tocar.");
  if (modo === "ponto") return recado("Toque em qualquer ponto para pegar a cor dele.");
  if (fonte === foto && analisada) return recado(contarAchados());
  recado("Toque num objeto, mesmo que ele não apareça marcado.");
}

function contarAchados() {
  const nomes = [...new Set(achados.map((a) => a.nome || "um objeto sem nome"))];
  if (!nomes.length) return "Não reconheci nenhum objeto, mas você pode tocar nele para recortar.";
  const lista = new Intl.ListFormat("pt-BR").format(nomes);
  return `Reconheci: ${lista}. Toque ${achados.length > 1 ? "em um deles" : "nele"} para pegar as cores.`;
}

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
  const caixa = (...medidas) => {
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(...medidas);
    else ctx.rect(...medidas.slice(0, 4)); // navegador mais antigo: canto reto
  };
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
      caixa(x, y, w, h, 10);
      ctx.stroke();
    }
    if (!a.nome) continue;
    ctx.fillStyle = "#ffffff";
    caixa(x + 6, y + 6, ctx.measureText(a.nome).width + 16, 26, 7);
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

// Sem o contorno, vale a área marcada em volta do objeto. Sem marca, não há o que recortar.
function dentroDaMarca({ x, y, w, h }) {
  const dentro = new Uint8Array(quadro.width * quadro.height);
  for (let i = 0; i < dentro.length; i++) {
    const px = i % quadro.width;
    const py = (i - px) / quadro.width;
    dentro[i] = px >= x && px <= x + w && py >= y && py <= y + h ? 1 : 0;
  }
  return dentro;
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

function medir(...captura) {
  if (python) python.capturar(...captura);
  else pendente = captura;
  orientar();
}

const proximaTela = () => new Promise((pronto) => requestAnimationFrame(() => setTimeout(pronto)));

async function tocar(evento) {
  if (recortando || !fonte) return;
  if (!copiarQuadro()) return recado("A imagem ainda não chegou. Espere um instante e toque de novo.");
  const r = marcas.getBoundingClientRect();
  const { escala, dx, dy } = encaixe();
  const x = Math.max(0, Math.min(quadro.width - 1, (evento.clientX - r.left - dx) / escala));
  const y = Math.max(0, Math.min(quadro.height - 1, (evento.clientY - r.top - dy) / escala));
  try {
    if (modo === "objeto" && modelos && (await tocarObjeto(x, y))) return;
    const ponto = disco(x, y);
    medir(ponto.pixels, "", miniatura(ponto.caixa), true);
  } catch (erro) {
    console.error(erro);
    recado("Não consegui pegar essa cor. Tente tocar de novo.");
  }
}

// Devolve false quando não há objeto para recortar, e aí o toque vale como um ponto.
async function tocarObjeto(x, y) {
  const objeto = objetoEm(x, y);
  recortando = true; // segura o quadro tocado enquanto o recorte roda
  try {
    recado("Recortando o objeto.");
    await proximaTela();
    let dentro = null;
    try {
      if (modelos.recortador) dentro = recortar(x, y, objeto);
    } catch (erro) {
      console.error(erro);
    }
    const semContorno = !dentro;
    if (semContorno && objeto) dentro = dentroDaMarca(objeto);
    if (!dentro) return false;
    const pixels = semAlfa(pincel.getImageData(0, 0, quadro.width, quadro.height).data, dentro);
    if (pixels.length < 3 * 60) return false;
    medir(pixels, objeto?.nome ?? "", miniatura(caixaDe(dentro), dentro), false);
    if (semContorno && python)
      recado("Não consegui achar o contorno. Usei a área marcada, que pode incluir um pouco do fundo.");
    return true;
  } finally {
    recortando = false;
  }
}

async function mudarModo(novo) {
  modo = novo;
  $("modo-ponto").setAttribute("aria-pressed", String(novo === "ponto"));
  $("modo-objeto").setAttribute("aria-pressed", String(novo === "objeto"));
  achados = [];
  analisada = false;
  if (fonte && quadro.width) desenharMarcas();
  orientar();
  if (novo === "ponto" || modelos) return;
  try {
    carregando ??= carregarModelos();
    modelos = await carregando;
  } catch (erro) {
    console.error(erro);
    carregando = null;
    if (modo !== "objeto") return;
    await mudarModo("ponto");
    return recado("Não consegui carregar o reconhecimento de objetos. Ainda dá para tocar num ponto.");
  }
  orientar();
}

// Fontes: câmera ou foto

async function abrirCamera() {
  if (!navigator.mediaDevices?.getUserMedia)
    return semCamera("Este navegador não deixa sites usarem a câmera. Abra no Chrome ou no Safari, ou use uma foto.");
  pararCamera();
  $("abrir").disabled = $("virar").disabled = true;
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: lado, width: { ideal: 1280 }, height: { ideal: 960 } },
      audio: false,
    });
  } catch (erro) {
    console.error(erro);
    return semCamera(
      {
        NotAllowedError: "A câmera está bloqueada. Libere nas permissões do navegador ou use uma foto.",
        NotReadableError: "Outro aplicativo está usando a câmera. Feche-o e tente de novo, ou use uma foto.",
      }[erro.name] ?? "Não encontrei uma câmera disponível. Você pode usar uma foto.",
    );
  } finally {
    $("abrir").disabled = $("virar").disabled = false;
  }
  // Primeiro mostra, depois toca: o iPhone não inicia um vídeo escondido.
  usar(video);
  video.play().catch(console.error);
  const fluxo = video.srcObject;
  setTimeout(() => {
    if (fonte === video && video.srcObject === fluxo && !video.videoWidth)
      semCamera("A câmera abriu, mas não mandou imagem. Tente de novo ou use uma foto.");
  }, 6000);
  const aparelhos = await navigator.mediaDevices.enumerateDevices();
  $("virar").hidden = aparelhos.filter((a) => a.kind === "videoinput").length < 2;
}

// Volta para a tela de entrada, com o aplicativo de câmera do celular como alternativa.
function semCamera(texto) {
  pararCamera();
  fonte = null;
  video.hidden = foto.hidden = $("comandos").hidden = $("mira").hidden = $("ao-vivo").hidden = true;
  $("entrada").hidden = $("reserva").hidden = false;
  recado(texto);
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

// Congela a imagem da câmera, para tocar com calma. O ajuste da folha branca continua valendo.
async function disparar() {
  if (fonte !== video) {
    if (!video.srcObject?.active) return abrirCamera();
    usar(video, true);
    return video.play().catch(console.error); // o iPhone pausa o vídeo que ficou escondido
  }
  const [w, h] = tamanhoDaFonte();
  if (!w) return recado("A imagem ainda não chegou. Espere um instante.");
  const tela = document.createElement("canvas");
  tela.width = w;
  tela.height = h;
  tela.getContext("2d").drawImage(video, 0, 0);
  URL.revokeObjectURL(foto.src);
  foto.src = tela.toDataURL("image/jpeg", 0.95);
  await foto.decode();
  usar(foto, true);
}

function usar(nova, mesmaLuz = false) {
  fonte = nova;
  const aberta = video.srcObject?.active;
  $("disparar").textContent =
    nova === video ? "Tirar foto" : aberta ? "Voltar para a câmera" : "Abrir câmera";
  video.hidden = nova !== video;
  foto.hidden = nova !== foto;
  $("entrada").hidden = true;
  $("comandos").hidden = false;
  $("mira").hidden = $("ao-vivo").hidden = false;
  if (!mesmaLuz) soltarFolha();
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
  if (!python) return orientar();
  if (!copiarQuadro()) return;
  const texto = python.folha(disco(quadro.width / 2, quadro.height / 2).pixels);
  $("folha").setAttribute("aria-pressed", String(texto.startsWith("Luz ajustada")));
  recado(texto);
}

// Laço: a cor da mira e, no modo Objeto, as marcas. Descansa pelo menos o tempo que trabalhou, para
// sobrar folga aos toques num celular lento. Um erro numa volta não pode parar as próximas.
function volta() {
  const inicio = performance.now();
  try {
    if (fonte && !recortando && !document.hidden && copiarQuadro()) {
      python?.ao_vivo(disco(quadro.width / 2, quadro.height / 2).pixels);
      if (modo === "objeto" && modelos?.detector && !analisada) {
        reconhecer();
        analisada = fonte === foto;
        if (analisada && python) orientar();
      }
      desenharMarcas();
    }
  } catch (erro) {
    console.error(erro);
  }
  setTimeout(volta, Math.max(180, performance.now() - inicio));
}

// Ao voltar de outro aplicativo, o celular pode ter pausado ou encerrado a câmera.
document.addEventListener("visibilitychange", () => {
  if (document.hidden || fonte !== video) return;
  if (video.srcObject?.active) video.play().catch(console.error);
  else abrirCamera();
});

marcas.addEventListener("click", tocar);
$("abrir").addEventListener("click", abrirCamera);
$("arquivo").addEventListener("change", abrirFoto);
$("arquivo-2").addEventListener("change", abrirFoto);
$("arquivo-3").addEventListener("change", abrirFoto);
$("modo-ponto").addEventListener("click", () => mudarModo("ponto"));
$("modo-objeto").addEventListener("click", () => mudarModo("objeto"));
$("disparar").addEventListener("click", disparar);
$("folha").addEventListener("click", ajustarFolha);
$("virar").addEventListener("click", () => {
  lado = lado === "environment" ? "user" : "environment";
  abrirCamera();
});

volta();
window.pythonPronto.then(
  (modulo) => {
    python = modulo;
    const captura = pendente;
    pendente = null;
    if (captura) python.capturar(...captura);
    if (fonte) orientar();
    else if ($("reserva").hidden) recado(""); // sem apagar o aviso de que a câmera não abriu
  },
  () => {
    pythonFalhou = true;
    $("ao-vivo").textContent = "Sem medição";
    orientar();
  },
);
