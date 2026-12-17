// Guarda o site no aparelho, para abrir rápido e funcionar sem internet depois da primeira visita.
// O que é nosso vem da rede primeiro, para nunca ficar velho. O que vem de fora tem versão fixa no
// endereço, então a cópia guardada vale sempre.

const CAIXA = "matiz-1";
const DE_FORA = [
  "cdn.jsdelivr.net",
  "storage.googleapis.com",
  "fonts.googleapis.com",
  "fonts.gstatic.com",
];

// A lista de arquivos do site é escrita na hora de montar.
async function guardarSite() {
  const nossos = await (await fetch("guardar.json", { cache: "no-store" })).json();
  await (await caches.open(CAIXA)).addAll(["./", ...nossos]);
}

self.addEventListener("install", (evento) => {
  evento.waitUntil(guardarSite());
  self.skipWaiting();
});

self.addEventListener("activate", (evento) => {
  const velhas = caches
    .keys()
    .then((nomes) => Promise.all(nomes.filter((n) => n !== CAIXA).map((n) => caches.delete(n))));
  evento.waitUntil(velhas.then(() => self.clients.claim()));
});

async function buscarEGuardar(pedido) {
  const resposta = await fetch(pedido);
  if (resposta.ok) {
    const copia = resposta.clone();
    caches
      .open(CAIXA)
      .then((c) => c.put(pedido, copia))
      .catch(() => {}); // sem espaço no aparelho: segue só pela rede
  }
  return resposta;
}

async function daRede(pedido) {
  try {
    return await buscarEGuardar(pedido);
  } catch (erro) {
    const guardada = await caches.match(pedido, { ignoreSearch: true });
    if (guardada) return guardada;
    throw erro;
  }
}

const daCaixa = async (pedido) => (await caches.match(pedido)) ?? buscarEGuardar(pedido);

self.addEventListener("fetch", (evento) => {
  const { request: pedido } = evento;
  if (pedido.method !== "GET") return;
  const { origin, hostname } = new URL(pedido.url);
  if (origin === location.origin) evento.respondWith(daRede(pedido));
  else if (DE_FORA.includes(hostname)) evento.respondWith(daCaixa(pedido));
});
