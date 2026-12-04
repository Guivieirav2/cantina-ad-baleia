// Guarda os arquivos das telas para abrir mais rápido e resistir a quedas curtas de Wi-Fi.
// Pedidos e dados da API nunca são guardados em cache.
const CACHE = "cantina-v1";
const ARQUIVOS = ["/static/app.css", "/static/comum.js", "/static/caixa.js", "/static/cozinha.js",
  "/static/relatorio.js", "/static/menu.js", "/static/login.js", "/static/icone.svg"];

self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ARQUIVOS))));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || !url.pathname.startsWith("/static/")) return;
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)));
});
