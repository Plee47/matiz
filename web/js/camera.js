// A câmera. Tocar congela a imagem: a partir daí nada tem pressa, e os toques dados antes de tudo
// carregar são atendidos quando a parte que falta chegar.

import { abrirCasa, guardar, guardarVarias, nomesDosAmbientes } from "./casa.js";
import { carregarCena, cenaPronta, lerCena } from "./cena.js";
import { pedir, pronto } from "./python.js";
import { $, limpar, numero, preparar } from "./util.js";
import { carregarVisao, objetoEm, recortar, reconhecer, visaoPronta } from "./visao.js";

const LADO = 640; // maior lado da imagem medida
const video = $("video");
const marcas = $("marcas");
const parada = $("parada"); // o que se vê com a imagem congelada, pintada ou não
const quadro = document.createElement("canvas"); // a imagem original, que nunca é pintada
const pincel = quadro.getContext("2d", { willReadFrequently: true });

let estado = "entrada"; // entrada, ao-vivo ou parada
let modo = "objeto";
let lado = "environment";
let achados = [];
let captura = null; // a medida que está no painel
let ambiente = null; // o que a leitura do ambiente achou na foto: as coisas e o mapa delas
let pintadas = 0;
let medidas = 0; // conta as capturas, para ignorar respostas que chegam tarde
let ultimoLugar = "";
let pythonPronto = false;
let pythonFalhou = false;
let medindoAoVivo = false;
let somando = false; // o próximo toque entra no objeto já medido, em vez de começar outro

const recado = (texto) => ($("recado").textContent = texto);
const ajusteLigado = () => $("folha").getAttribute("aria-pressed") === "true";

// Telas

function ir(novo) {
  estado = novo;
  const aoVivo = novo === "ao-vivo";
  video.hidden = !aoVivo;
  parada.hidden = novo !== "parada";
  $("entrada").hidden = novo !== "entrada";
  $("baixo").hidden = !aoVivo;
  $("ajustes").hidden = !aoVivo;
  $("mira").hidden = $("ao-vivo").hidden = !aoVivo;
  $("fechar").hidden = novo !== "parada";
  $("palco").classList.toggle("com-controles", aoVivo);
  if (novo !== "parada") fecharMedida();
  if (aoVivo) video.play().catch(console.error); // o iPhone pausa o vídeo que ficou escondido
  achados = [];
  limparMarcas();
  orientar();
}

function orientar() {
  if (estado === "entrada") return;
  if (pythonFalhou) return recado("Não consegui carregar a medição. Confira a conexão e recarregue.");
  if (estado === "parada") return;
  const dicas = {
    ponto: "Toque em qualquer ponto para pegar a cor dele.",
    objeto: "Toque num objeto.",
    cena: "Tire a foto para ler tudo o que há no ambiente.",
  };
  recado(dicas[modo]);
}

function fecharMedida() {
  medidas++;
  captura = ambiente = null;
  document.body.classList.remove("medindo", "lendo");
  $("comparar").hidden = $("somar").hidden = $("para-lista").hidden = true;
  esperarParte(false);
}

function esperarParte(sim) {
  somando = sim;
  $("somar").setAttribute("aria-pressed", String(sim));
}

// Imagem e coordenadas

function copiar(fonte, w, h) {
  if (!w) return false;
  const escala = Math.min(1, LADO / Math.max(w, h));
  quadro.width = Math.round(w * escala);
  quadro.height = Math.round(h * escala);
  pincel.drawImage(fonte, 0, 0, quadro.width, quadro.height);
  return true;
}

const copiarVideo = () => copiar(video, video.videoWidth, video.videoHeight);

function congelar() {
  parada.width = quadro.width;
  parada.height = quadro.height;
  parada.getContext("2d").drawImage(quadro, 0, 0);
  ir("parada");
}

// Ao vivo a imagem cobre a tela e perde as bordas; congelada, ela cabe inteira.
function encaixe() {
  const { clientWidth: L, clientHeight: A } = marcas;
  const razoes = [L / quadro.width, A / quadro.height];
  const escala = estado === "ao-vivo" ? Math.max(...razoes) : Math.min(...razoes);
  return {
    escala,
    dx: (L - quadro.width * escala) / 2,
    dy: (A - quadro.height * escala) / 2,
  };
}

function noQuadro(evento) {
  const r = marcas.getBoundingClientRect();
  const { escala, dx, dy } = encaixe();
  const x = (evento.clientX - r.left - dx) / escala;
  const y = (evento.clientY - r.top - dy) / escala;
  const fora = x < 0 || y < 0 || x >= quadro.width || y >= quadro.height;
  return fora ? null : [x, y];
}

function disco(x, y) {
  const r = Math.max(3, Math.round(Math.min(quadro.width, quadro.height) * 0.015));
  const x0 = Math.max(0, Math.min(quadro.width - 2 * r, Math.round(x) - r));
  const y0 = Math.max(0, Math.min(quadro.height - 2 * r, Math.round(y) - r));
  return { x: x0, y: y0, w: 2 * r, h: 2 * r };
}

// Marcas em volta dos objetos reconhecidos

const limparMarcas = () => preparar(marcas);

function desenharMarcas() {
  const [ctx, L, A] = preparar(marcas);
  const { escala, dx, dy } = encaixe();
  const caixa = (...medida) => {
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(...medida);
    else ctx.rect(...medida.slice(0, 4)); // navegador mais antigo: canto reto
  };
  ctx.font = '600 15px "Atkinson Hyperlegible Next", sans-serif';
  for (const a of achados) {
    const x = Math.max(4, dx + a.x * escala);
    const y = Math.max(4, dy + a.y * escala);
    const w = Math.min(L - 4, dx + (a.x + a.w) * escala) - x;
    const h = Math.min(A - 4, dy + (a.y + a.h) * escala) - y;
    if (w < 12 || h < 12) continue;
    for (const [cor, grossura] of [["rgb(0 0 0 / 0.5)", 5], ["#ffffff", 2.5]]) {
      ctx.strokeStyle = cor;
      ctx.lineWidth = grossura;
      caixa(x, y, w, h, 14);
      ctx.stroke();
    }
    if (!a.nome) continue;
    ctx.fillStyle = "#ffffff";
    caixa(x + 8, y + 8, ctx.measureText(a.nome).width + 20, 28, 14);
    ctx.fill();
    ctx.fillStyle = "#171717";
    ctx.fillText(a.nome, x + 18, y + 27);
  }
}

// Toque e medida

async function tocar(evento) {
  if (estado === "entrada") return;
  if (estado === "ao-vivo") {
    if (!copiarVideo()) return recado("A imagem ainda não chegou. Espere um instante.");
    const ponto = noQuadro(evento);
    congelar();
    return modo === "cena" ? lerAmbiente() : medir(ponto);
  }
  const ponto = noQuadro(evento);
  if (!ponto) return;
  if (!ambiente) return medir(ponto, somando ? captura : null);
  // Com o ambiente lido, o toque escolhe uma das coisas da lista.
  const qual = ambiente.mapa[Math.floor(ponto[1]) * quadro.width + Math.floor(ponto[0])];
  if (!captura && qual < ambiente.regioes.length) abrirRegiao(qual);
}

async function disparar() {
  if (!copiarVideo()) return recado("A imagem ainda não chegou. Espere um instante.");
  congelar();
  const centro = [quadro.width / 2, quadro.height / 2];
  if (modo === "objeto") return procurar();
  if (modo === "cena") return lerAmbiente();
  medir(centro);
}

// Com a foto parada: diz o que reconheceu e espera o toque.
async function procurar() {
  const minha = ++medidas;
  recado("Procurando objetos.");
  if (!(await esperarVisao()) || minha !== medidas) return;
  achados = reconhecer(quadro);
  desenharMarcas();
  const nomes = [...new Set(achados.map((a) => a.nome).filter(Boolean))];
  recado(
    nomes.length
      ? `Reconheci: ${new Intl.ListFormat("pt-BR").format(nomes)}. Toque para ver as cores.`
      : "Não reconheci nada pelo nome, mas pode tocar no que quiser.",
  );
}

async function esperarVisao() {
  if (visaoPronta()) return true;
  recado("Carregando o reconhecimento de objetos. Só demora na primeira vez.");
  try {
    await carregarVisao();
    return true;
  } catch (erro) {
    console.error(erro);
    recado("Não consegui carregar o reconhecimento de objetos. Use o modo Ponto ou Ambiente.");
    return false;
  }
}

async function medir([x, y], anterior = null) {
  const minha = ++medidas;
  const tarde = () => minha !== medidas;
  captura = null;
  document.body.classList.add("medindo");
  $("painel").scrollTop = 0;
  $("captura-titulo").textContent = pythonPronto ? "Medindo" : "Preparando a medição";
  $("medida").hidden = true;
  $("comparar").hidden = $("somar").hidden = true;
  esperarParte(false);
  parada.getContext("2d").drawImage(quadro, 0, 0); // apaga a tinta do objeto anterior

  const { width: W, height: H } = quadro;
  let dentro = new Uint8Array(W * H);
  let caixa = { x: 0, y: 0, w: W, h: H };
  let nome = modo === "cena" ? "Foto inteira" : "";
  let aviso = "";
  try {
    if (modo === "cena") dentro.fill(1);
    let recorte = null;
    if (modo === "objeto") {
      const temVisao = await esperarVisao();
      if (tarde()) return;
      if (!temVisao) return fecharMedida();
      if (!achados.length) achados = reconhecer(quadro);
      const objeto = objetoEm(achados, x, y);
      recorte = recortar(quadro, x, y, objeto);
      nome = objeto?.nome ?? "";
      if (recorte) {
        ({ dentro } = recorte);
        caixa = caixaDe(dentro);
        if (!recorte.exato) aviso = "Não achei o contorno: usei a área marcada, com um pouco do fundo.";
      }
    }
    const ponto = modo === "ponto" || (modo === "objeto" && !recorte);
    if (ponto) {
      caixa = disco(x, y);
      for (let i = caixa.y; i < caixa.y + caixa.h; i++)
        dentro.fill(1, i * W + caixa.x, i * W + caixa.x + caixa.w);
    }
    if (anterior) {
      anterior.dentro.forEach((v, i) => v && (dentro[i] = 1));
      caixa = caixaDe(dentro);
      nome = anterior.nome || nome;
    }
    limparMarcas();
    recado(pythonPronto ? aviso : "Toque guardado. As cores aparecem assim que a medição carregar.");
    const imagem = miniatura(caixa, ponto ? null : dentro);
    const rgba = new Uint8Array(pincel.getImageData(0, 0, W, H).data.buffer);
    const r = await pedir("capturar", rgba, W, H, dentro, ponto, x, y);
    const sobre = await pedir("sobre_o_tom", r.tom);
    if (tarde()) return;
    recado(aviso);
    captura = { ...r, ...sobre, ponto, nome, imagem, dentro, ideia: "" };
    mostrarMedida();
    if (anterior?.ideia) manterIdeia(anterior.ideia);
    if (ajusteLigado()) pintar(); // mostra a foto já com a luz corrigida
  } catch (erro) {
    if (tarde()) return;
    console.error(erro);
    fecharMedida();
    if (pythonFalhou) orientar();
    else recado("Não consegui medir. Tente tocar de novo.");
  }
}

function caixaDe(dentro) {
  const W = quadro.width;
  let [x0, y0, x1, y1] = [W, quadro.height, -1, -1];
  for (let i = 0; i < dentro.length; i++) {
    if (!dentro[i]) continue;
    const x = i % W;
    const y = (i - x) / W;
    [x0, y0, x1, y1] = [Math.min(x0, x), Math.min(y0, y), Math.max(x1, x), Math.max(y1, y)];
  }
  return { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
}

// Um retrato pequeno do que foi tocado, com o fundo em cinza médio.
function miniatura({ x, y, w, h }, dentro) {
  const recorte = document.createElement("canvas");
  [recorte.width, recorte.height] = [w, h];
  const imagem = pincel.getImageData(x, y, w, h);
  if (dentro)
    for (let i = 0; i < w * h; i++) {
      const origem = (y + Math.floor(i / w)) * quadro.width + x + (i % w);
      if (!dentro[origem]) imagem.data.set([119, 119, 119], 4 * i);
    }
  recorte.getContext("2d").putImageData(imagem, 0, 0);
  const pequena = document.createElement("canvas");
  const escala = Math.min(1, 128 / Math.max(w, h));
  pequena.width = Math.max(1, Math.round(w * escala));
  pequena.height = Math.max(1, Math.round(h * escala));
  pequena.getContext("2d").drawImage(recorte, 0, 0, pequena.width, pequena.height);
  return pequena.toDataURL("image/jpeg", 0.8);
}

// Painel da medida

const maiuscula = (texto) => texto.charAt(0).toUpperCase() + texto.slice(1);

const amostra = (classe, cor, nome, detalhe, pressionada) =>
  `<button type="button" class="amostra ${classe}" data-cor="${cor}" aria-pressed="${pressionada}">` +
  `<i style="background:${cor}"></i><span>${limpar(nome)}<small>${detalhe}</small></span></button>`;

function mostrarMedida() {
  const { tons, ponto, nome } = captura;
  $("captura-titulo").textContent = nome || maiuscula(tons[0].nome);
  mostrarTons();
  $("experimentar").hidden = ponto;
  $("somar").hidden = modo !== "objeto" || ponto;
  if (!ponto) mostrarLatas();
  $("nome").value = nome;
  $("nome").placeholder = maiuscula(tons[0].nome);
  $("lugares").innerHTML = nomesDosAmbientes()
    .map((a) => `<button type="button">${limpar(a)}</button>`)
    .join("");
  $("ambiente").value = ultimoLugar;
  marcarLugar();
  $("medida").hidden = false;
}

function mostrarPerto() {
  const { catalogo, parecida } = captura;
  const perto = `<i style="background:${catalogo.hex}"></i><span>No catálogo, a mais próxima é <b>${limpar(catalogo.nome)}</b>, com diferença ${numero(catalogo.delta, 1)}.`;
  const igual = parecida
    ? ` Em casa, parece com ${limpar(parecida.nome)} (${limpar(parecida.ambiente)}).`
    : "";
  $("catalogo-perto").innerHTML = `${perto}${igual}</span>`;
}

function mostrarTons() {
  const { tons, tom, ponto } = captura;
  $("tons").innerHTML = tons
    .map((t, i) =>
      amostra("", t.hex, t.nome, `<span class="codigo">${t.hex}</span>`, !ponto && tons.length > 1 && i === tom),
    )
    .join("");
  [...$("tons").children].forEach((b, i) => b.style.setProperty("--parte", `${tons[i].parte * 100}%`));
  $("experimentar-titulo").textContent =
    tons.length > 1 ? `Trocar o ${tons[tom].nome} por` : "Experimente outra cor";
  mostrarPerto();
}

function mostrarLatas() {
  const { tons, tom, sugestoes } = captura;
  $("latas").innerHTML =
    amostra("original", tons[tom].hex, "Como é", "original", true) +
    sugestoes.map((s) => amostra("", s.hex, s.nome, s.regra, false)).join("") +
    '<label class="amostra lata-livre"><i style="background:#777777"></i><span>Outra<small>você escolhe</small></span>' +
    '<input type="color" value="#2f7d8f" aria-label="Escolher outra cor" /></label>';
  $("latas").scrollLeft = 0;
  $("latas").querySelector("input").addEventListener("input", ({ target }) => {
    target.parentElement.querySelector("i").style.background = target.value;
    experimentar(target.value, target.parentElement);
  });
}

// Depois de incluir outra parte, a cor que estava sendo experimentada continua.
function manterIdeia(cor) {
  const igual = $("latas").querySelector(`button:not(.original)[data-cor="${cor}"]`);
  const livre = $("latas").querySelector(".lata-livre");
  if (!igual) livre.querySelector("i").style.background = livre.querySelector("input").value = cor;
  experimentar(cor, igual ?? livre);
}

function experimentar(cor, lata) {
  captura.ideia = cor;
  for (const b of $("latas").querySelectorAll("button"))
    b.setAttribute("aria-pressed", String(b === lata));
  $("latas").querySelector(".lata-livre").classList.toggle("escolhida", lata.tagName === "LABEL");
  $("comparar").hidden = !cor;
  pintar();
}

async function pintar(cor = captura.ideia) {
  const minha = ++pintadas;
  const desta = captura;
  if (!cor && !ajusteLigado()) return parada.getContext("2d").drawImage(quadro, 0, 0);
  const bytes = await pedir("pintar", desta.tom, cor || null);
  if (minha !== pintadas || desta !== captura) return; // a pessoa já pediu outra cor
  const imagem = new ImageData(new Uint8ClampedArray(bytes.buffer), quadro.width, quadro.height);
  parada.getContext("2d").putImageData(imagem, 0, 0);
}

function marcarLugar(campo = "ambiente", botoes = "lugares") {
  const atual = $(campo).value.trim().toLowerCase();
  for (const b of $(botoes).children)
    b.setAttribute("aria-pressed", String(b.textContent.toLowerCase() === atual));
}

async function enviar(evento) {
  evento.preventDefault();
  const lugar = $("ambiente").value.trim();
  if (!lugar) {
    recado("Escolha um cômodo ou escreva o nome dele.");
    return $("ambiente").focus();
  }
  if (!captura) return;
  const { imagem, ideia, tom } = captura;
  const texto = await guardar(lugar, $("nome").value, imagem, ideia, tom);
  ultimoLugar = lugar;
  if (ambiente) voltarParaLista();
  else voltar();
  recado(texto);
}

// Ambiente inteiro: a foto vira uma lista de coisas, cada uma com as suas cores.

async function lerAmbiente() {
  const minha = ++medidas;
  const tarde = () => minha !== medidas;
  captura = ambiente = null;
  document.body.classList.add("medindo", "lendo");
  $("painel").scrollTop = 0;
  $("cena-titulo").textContent = "Lendo o ambiente";
  $("cena-corpo").hidden = true;
  $("comparar").hidden = $("somar").hidden = $("para-lista").hidden = true;
  limparMarcas();
  parada.getContext("2d").drawImage(quadro, 0, 0);
  try {
    if (!cenaPronta()) recado("Carregando o modelo de cena. Só demora na primeira vez.");
    try {
      await carregarCena();
    } catch (erro) {
      console.error(erro);
      if (tarde()) return;
      document.body.classList.remove("lendo");
      await medir([quadro.width / 2, quadro.height / 2]);
      return recado("Não consegui carregar o modelo de cena. Estas são as cores da foto inteira.");
    }
    if (tarde()) return;
    recado("Separando o que há na foto.");
    const lida = await lerCena(quadro);
    const objetos = await objetosDaFoto();
    if (tarde()) return;
    const { width: W, height: H } = quadro;
    const recortes = new Uint8Array(objetos.length * W * H);
    objetos.forEach((o, i) => recortes.set(o.dentro, i * W * H));
    const rgba = new Uint8Array(pincel.getImageData(0, 0, W, H).data.buffer);
    if (!pythonPronto) recado("Foto lida. As cores aparecem assim que a medição carregar.");
    const sobre = {
      largura: W,
      altura: H,
      mapa: [lida.largura, lida.altura],
      objetos: objetos.map(({ nome, marca }) => ({ nome, marca })),
    };
    const pedido = [rgba, lida.grupo, lida.certeza, recortes, JSON.stringify(sobre)];
    const { regioes } = await pedir("cena", ...pedido);
    const mapa = await pedir("cena_mapa");
    if (tarde()) return;
    ambiente = { regioes, mapa };
    mostrarAmbiente();
  } catch (erro) {
    if (tarde()) return;
    console.error(erro);
    fecharMedida();
    if (pythonFalhou) orientar();
    else recado("Não consegui ler esta foto. Tente de novo.");
  }
}

// Os objetos que o reconhecimento sabe nomear, já recortados. Se ele não carregar, a lista sai só
// com o que o modelo de cena separou.
async function objetosDaFoto() {
  try {
    await carregarVisao();
  } catch (erro) {
    console.error(erro);
    return [];
  }
  const objetos = [];
  for (const a of reconhecer(quadro)) {
    if (!a.nome) continue;
    const recorte = recortar(quadro, a.x + a.w / 2, a.y + a.h / 2, a);
    if (recorte?.exato) objetos.push({ nome: a.nome, marca: [a.x, a.y, a.w, a.h], dentro: recorte.dentro });
  }
  return objetos;
}

function mostrarAmbiente() {
  const { regioes, mapa } = ambiente;
  ambiente.dentro = regioes.map((_, i) => Uint8Array.from(mapa, (v) => (v === i ? 1 : 0)));
  $("cena-titulo").textContent = regioes.length ? "O que há aqui" : "Não separei nada";
  $("cena-nota").textContent = regioes.length
    ? "Desmarque o que não quiser guardar. Em Ver, dá para experimentar outra cor."
    : "Não reconheci nada com segurança nesta foto. Volte e use o modo Objeto ou Ponto.";
  $("cena").classList.toggle("vazia", !regioes.length);
  $("coisas").innerHTML = regioes
    .map((r, i) => {
      const [x, y, w, h] = r.caixa;
      r.imagem = miniatura({ x, y, w, h }, ambiente.dentro[i]);
      const cores = r.tons
        .map((t) => `<span><i class="bolinha" style="background:${t.hex}"></i>${t.nome}</span>`)
        .join("");
      return (
        `<li><input type="checkbox" id="coisa-${i}" checked /><img src="${r.imagem}" alt="" />` +
        `<label for="coisa-${i}"><b>${limpar(r.nome)}</b><span class="cores">${cores}</span></label>` +
        `<button type="button" data-ver="${i}" aria-label="Ver ${limpar(r.nome)}">Ver</button></li>`
      );
    })
    .join("");
  $("cena-lugares").innerHTML = nomesDosAmbientes()
    .map((a) => `<button type="button">${limpar(a)}</button>`)
    .join("");
  $("cena-ambiente").value = ultimoLugar;
  marcarLugar("cena-ambiente", "cena-lugares");
  contarMarcadas();
  $("cena-corpo").hidden = false;
  recado("");
  desenharNomes();
}

function contarMarcadas() {
  const quantas = $("coisas").querySelectorAll("input:checked").length;
  $("cena-guardar").disabled = !quantas;
  $("cena-guardar").textContent = quantas === 1 ? "Guardar 1 coisa" : `Guardar ${quantas} coisas`;
}

// O ponto de cada coisa mais afastado da borda dela. O nome vai ali: o meio de uma mesa com uma
// xícara em cima cairia na xícara.
function pontosDentro(mapa, W, H, quantas) {
  const longe = new Uint16Array(mapa.length);
  for (let i = 0; i < mapa.length; i++) {
    const x = i % W;
    const cima = i >= W && mapa[i - W] === mapa[i] ? longe[i - W] : 0;
    const antes = x && mapa[i - 1] === mapa[i] ? longe[i - 1] : 0;
    longe[i] = Math.min(cima, antes) + 1;
  }
  const pontos = Array.from({ length: quantas }, () => [0, 0, 0]);
  for (let i = mapa.length - 1; i >= 0; i--) {
    const x = i % W;
    const baixo = i + W < mapa.length && mapa[i + W] === mapa[i] ? longe[i + W] : 0;
    const depois = x + 1 < W && mapa[i + 1] === mapa[i] ? longe[i + 1] : 0;
    longe[i] = Math.min(longe[i], Math.min(baixo, depois) + 1);
    const ponto = pontos[mapa[i]];
    if (ponto && longe[i] > ponto[2]) pontos[mapa[i]] = [x, (i - x) / W, longe[i]];
  }
  return pontos;
}

// Sobre a foto: uma linha onde uma coisa encosta na outra e o nome de cada uma.
function desenharNomes() {
  const [ctx] = preparar(marcas);
  const { escala, dx, dy } = encaixe();
  const { width: W, height: H } = quadro;
  const { mapa, regioes } = ambiente;
  const linhas = new ImageData(W, H);
  for (let i = 0; i < mapa.length; i++) {
    const v = mapa[i];
    const x = i % W;
    const muda = (x + 1 < W && mapa[i + 1] !== v) || (i + W < mapa.length && mapa[i + W] !== v);
    if (muda) linhas.data.set([255, 255, 255, 235], 4 * i);
  }
  const pontos = pontosDentro(mapa, W, H, regioes.length);
  const tela = document.createElement("canvas");
  [tela.width, tela.height] = [W, H];
  tela.getContext("2d").putImageData(linhas, 0, 0);
  ctx.drawImage(tela, dx, dy, W * escala, H * escala);
  ctx.font = '600 14px "Atkinson Hyperlegible Next", sans-serif';
  ctx.textAlign = "center";
  regioes.forEach((r, i) => {
    const [px, py, n] = pontos[i];
    if (!n) return;
    const [x, y] = [dx + px * escala, dy + py * escala];
    const largura = ctx.measureText(r.nome).width + 18;
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x - largura / 2, y - 13, largura, 26, 13);
    else ctx.rect(x - largura / 2, y - 13, largura, 26);
    ctx.fill();
    ctx.fillStyle = "#171717";
    ctx.fillText(r.nome, x, y + 5);
  });
  ctx.textAlign = "start";
}

// Leva uma coisa da lista para o painel de medida, onde dá para experimentar outra cor.
async function abrirRegiao(qual) {
  const minha = ++medidas;
  const regiao = ambiente.regioes[qual];
  document.body.classList.remove("lendo");
  $("painel").scrollTop = 0;
  $("captura-titulo").textContent = "Medindo";
  $("medida").hidden = true;
  limparMarcas();
  const medida = await pedir("cena_abrir", qual);
  const sobre = await pedir("sobre_o_tom", medida.tom);
  if (minha !== medidas) return;
  const { nome, imagem } = regiao;
  captura = { ...medida, ...sobre, ponto: false, nome, imagem, dentro: ambiente.dentro[qual], ideia: "" };
  mostrarMedida();
  $("para-lista").hidden = false;
  if (ajusteLigado()) pintar();
}

function voltarParaLista() {
  medidas++;
  pintadas++;
  captura = null;
  parada.getContext("2d").drawImage(quadro, 0, 0);
  document.body.classList.add("lendo");
  $("comparar").hidden = $("para-lista").hidden = true;
  $("painel").scrollTop = 0;
  desenharNomes();
}

async function guardarAmbiente(evento) {
  evento.preventDefault();
  const lugar = $("cena-ambiente").value.trim();
  if (!lugar) {
    recado("Escolha um cômodo ou escreva o nome do lugar.");
    return $("cena-ambiente").focus();
  }
  const itens = [...$("coisas").querySelectorAll("input:checked")].map((caixa) => {
    const qual = Number(caixa.id.slice(6));
    const { nome, imagem } = ambiente.regioes[qual];
    return { qual, nome, imagem };
  });
  const texto = await guardarVarias(lugar, itens);
  ultimoLugar = lugar;
  voltar();
  recado(texto);
}

// Câmera e foto

function pararCamera() {
  video.srcObject?.getTracks().forEach((t) => t.stop());
  video.srcObject = null;
}

async function abrirCamera() {
  if (!navigator.mediaDevices?.getUserMedia)
    return semCamera("Este navegador não deixa sites usarem a câmera. Abra no Chrome ou no Safari, ou use uma foto.");
  pararCamera();
  recado("");
  $("abrir").disabled = $("virar").disabled = true;
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: lado, width: { ideal: 1280 }, height: { ideal: 960 } },
      audio: false,
    });
  } catch (erro) {
    console.error(erro);
    const motivos = {
      NotAllowedError: "A câmera está bloqueada. Libere nas permissões do navegador ou use uma foto.",
      NotReadableError: "Outro aplicativo está usando a câmera. Feche-o e tente de novo, ou use uma foto.",
    };
    return semCamera(motivos[erro.name] ?? "Não encontrei uma câmera. Você pode usar uma foto.");
  } finally {
    $("abrir").disabled = $("virar").disabled = false;
  }
  soltarFolha();
  ir("ao-vivo");
  adiantarVisao();
  const fluxo = video.srcObject;
  setTimeout(() => {
    if (video.srcObject === fluxo && !video.videoWidth)
      semCamera("A câmera abriu, mas não mandou imagem. Tente de novo ou use uma foto.");
  }, 6000);
  const aparelhos = await navigator.mediaDevices.enumerateDevices();
  $("virar").hidden = aparelhos.filter((a) => a.kind === "videoinput").length < 2;
}

// Começa a baixar o que o modo escolhido vai usar já na abertura, sem atrapalhar se falhar.
function adiantarVisao() {
  if (modo !== "ponto") carregarVisao().catch(console.error);
  if (modo === "cena") carregarCena().catch(console.error);
}

function semCamera(texto) {
  pararCamera();
  ir("entrada");
  $("reserva").hidden = false;
  recado(texto);
}

async function abrirFoto({ target }) {
  const arquivo = target.files[0];
  target.value = "";
  if (!arquivo) return;
  const foto = new Image();
  foto.src = URL.createObjectURL(arquivo);
  try {
    await foto.decode();
  } catch {
    return recado("Não consegui abrir essa imagem. Tente uma foto em JPG ou PNG.");
  } finally {
    URL.revokeObjectURL(foto.src);
  }
  copiar(foto, foto.naturalWidth, foto.naturalHeight);
  soltarFolha();
  pararCamera();
  congelar();
  if (modo === "cena") lerAmbiente();
  else if (modo === "objeto") procurar();
  else recado("Toque em qualquer ponto para pegar a cor dele.");
}

function voltar() {
  recado("");
  if (video.srcObject?.active) ir("ao-vivo");
  else ir("entrada");
}

function soltarFolha() {
  if (ajusteLigado()) pedir("sem_folha").catch(console.error);
  $("folha").setAttribute("aria-pressed", "false");
}

async function ajustarFolha() {
  if (ajusteLigado()) {
    soltarFolha();
    return recado("Ajuste de luz desligado.");
  }
  if (!copiarVideo()) return;
  const { certo, texto } = await pedir("folha", doCentro());
  $("folha").setAttribute("aria-pressed", String(certo));
  recado(texto);
}

function doCentro() {
  const { x, y, w, h } = disco(quadro.width / 2, quadro.height / 2);
  const { data } = pincel.getImageData(x, y, w, h);
  return Uint8Array.from({ length: w * h * 3 }, (_, i) => data[4 * Math.floor(i / 3) + (i % 3)]);
}

// Laço da câmera ao vivo. Descansa pelo menos o tempo que trabalhou, para sobrar folga aos toques num
// celular lento. Um erro numa volta não pode parar as próximas.
function volta() {
  const inicio = performance.now();
  try {
    if (estado === "ao-vivo" && !document.hidden && copiarVideo()) {
      if (pythonPronto && !medindoAoVivo) mostrarAoVivo();
      if (modo === "objeto" && visaoPronta()) {
        achados = reconhecer(quadro);
        desenharMarcas();
      }
    }
  } catch (erro) {
    console.error(erro);
  }
  setTimeout(volta, Math.max(180, performance.now() - inicio));
}

async function mostrarAoVivo() {
  medindoAoVivo = true;
  try {
    const { hex, nome } = await pedir("ao_vivo", doCentro());
    $("ao-vivo").innerHTML = `<i style="background:${hex}"></i>${nome}`;
  } finally {
    medindoAoVivo = false;
  }
}

// Ligações

marcas.addEventListener("click", tocar);
$("abrir").addEventListener("click", abrirCamera);
for (const id of ["arquivo", "arquivo-2", "arquivo-3"]) $(id).addEventListener("change", abrirFoto);
$("disparar").addEventListener("click", disparar);
$("fechar").addEventListener("click", voltar);
$("folha").addEventListener("click", ajustarFolha);
$("virar").addEventListener("click", () => {
  lado = lado === "environment" ? "user" : "environment";
  abrirCamera();
});
$("modos").addEventListener("click", ({ target }) => {
  const botao = target.closest("button");
  if (!botao) return;
  modo = botao.dataset.modo;
  for (const b of $("modos").children) b.setAttribute("aria-pressed", String(b === botao));
  achados = [];
  limparMarcas();
  orientar();
  adiantarVisao();
});

$("tons").addEventListener("click", async ({ target }) => {
  const i = [...$("tons").children].indexOf(target.closest("button"));
  if (i < 0 || captura.ponto) return;
  const desta = captura;
  Object.assign(captura, { tom: i, ideia: "" });
  mostrarTons();
  const sobre = await pedir("sobre_o_tom", i);
  if (desta !== captura || captura.tom !== i) return;
  Object.assign(captura, sobre);
  mostrarPerto();
  mostrarLatas();
  $("comparar").hidden = true;
  pintar();
});
$("latas").addEventListener("click", ({ target }) => {
  const lata = target.closest("button");
  if (lata) experimentar(lata.classList.contains("original") ? "" : lata.dataset.cor, lata);
});
$("somar").addEventListener("click", () => {
  esperarParte(!somando);
  recado(somando ? "Toque na parte que faltou." : "");
});
const mostrarAntes = () => {
  if (ajusteLigado()) return pintar(null);
  pintadas++;
  parada.getContext("2d").drawImage(quadro, 0, 0);
};
$("comparar").addEventListener("pointerdown", mostrarAntes);
for (const fim of ["pointerup", "pointerleave", "pointercancel"])
  $("comparar").addEventListener(fim, () => captura && pintar());
$("comparar").addEventListener("keydown", (e) => e.key === " " && mostrarAntes());
$("comparar").addEventListener("keyup", (e) => e.key === " " && pintar());
$("comparar").addEventListener("contextmenu", (e) => e.preventDefault());

$("lugares").addEventListener("click", ({ target }) => {
  const botao = target.closest("button");
  if (!botao) return;
  $("ambiente").value = botao.textContent;
  marcarLugar();
});
$("ambiente").addEventListener("input", () => marcarLugar());
$("captura").addEventListener("submit", enviar);

$("coisas").addEventListener("click", ({ target }) => {
  const { ver } = target.closest("button")?.dataset ?? {};
  if (ver) abrirRegiao(Number(ver));
});
$("coisas").addEventListener("change", contarMarcadas);
$("cena-lugares").addEventListener("click", ({ target }) => {
  const botao = target.closest("button");
  if (!botao) return;
  $("cena-ambiente").value = botao.textContent;
  marcarLugar("cena-ambiente", "cena-lugares");
});
$("cena-ambiente").addEventListener("input", () => marcarLugar("cena-ambiente", "cena-lugares"));
$("cena").addEventListener("submit", guardarAmbiente);
$("para-lista").addEventListener("click", () => {
  voltarParaLista();
  recado("");
});

const verCasa = (sim) => document.body.classList.toggle("em-casa", sim);
for (const id of ["abrir-casa", "entrada-casa"]) $(id).addEventListener("click", () => verCasa(true));
$("fechar-casa").addEventListener("click", () => {
  verCasa(false);
  if (estado === "ao-vivo") video.play().catch(console.error);
});

new ResizeObserver(() => {
  if (ambiente && !captura) desenharNomes();
  else if (achados.length && !captura) desenharMarcas();
  else limparMarcas();
}).observe(marcas);

// Ao voltar de outro aplicativo, o celular pode ter pausado ou encerrado a câmera.
document.addEventListener("visibilitychange", () => {
  if (document.hidden || estado !== "ao-vivo") return;
  if (video.srcObject?.active) video.play().catch(console.error);
  else abrirCamera();
});

pronto.then(
  () => (pythonPronto = true),
  () => {
    pythonFalhou = true;
    $("ao-vivo").textContent = "Sem medição";
    orientar();
  },
);
abrirCasa();
volta();
