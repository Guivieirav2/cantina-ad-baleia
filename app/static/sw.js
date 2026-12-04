// Guarda os arquivos das telas para resistir a quedas curtas de Wi-Fi.
// Estratégia "rede primeiro": busca sempre a versão nova e só usa o cache se a rede falhar,
// para que uma atualização do sistema chegue aos celulares sem precisar limpar o navegador.
// Pedidos e dados da API nunca são guardados em cache.
const CACHE = "cantina-v2";
const ARQUIVOS = ["/static/app.css", "/static/comum.js", "/static/caixa.js", "/static/cozinha.js",
  "/static/relatorio.js", "/static/menu.js", "/static/login.js", "/static/icone.svg"];

self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ARQUIVOS))));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || !url.pathname.startsWith("/static/")) return;
  e.respondWith(
    fetch(e.request)
      .then((resposta) => {
        const copia = resposta.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copia));
        return resposta;
      })
      .catch(() => caches.match(e.request)),
  );
});
