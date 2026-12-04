import { api, ativarSair, elemento } from "./comum.js";

ativarSair();
const LIMITE_ATRASO_MIN = 10;
let pendentes = [];
let somAtivo = false;
let audio = null;

const fila = document.getElementById("fila");
const aviso = document.getElementById("aviso");

function minutosDesde(iso) {
  return Math.floor((Date.now() - new Date(iso).getTime()) / 60000);
}

function desenharFila() {
  fila.replaceChildren();
  document.getElementById("contador").textContent = pendentes.length ? `(${pendentes.length})` : "";
  if (!pendentes.length) {
    fila.append(elemento("p", "vazio", "Nenhum pedido aguardando."));
    return;
  }
  for (const p of pendentes) {
    const min = minutosDesde(p.criado_em);
    const atrasado = min >= LIMITE_ATRASO_MIN;
    const cartao = elemento("article", `cartao pedido ${atrasado ? "atrasado" : "aguardando"}`);
    cartao.append(elemento("h3", "", `Senha ${String(p.senha).padStart(3, "0")}`));
    cartao.append(elemento("p", "status",
      atrasado ? `⚠ Atrasado · há ${min} min` : `⏳ Aguardando · há ${min} min`));
    const lista = elemento("ul");
    for (const i of p.itens) lista.append(elemento("li", "", `${i.quantidade} × ${i.nome}`));
    cartao.append(lista);
    const botao = elemento("button", "primario", "✓ Pronto");
    botao.type = "button";
    botao.setAttribute("aria-label", `Marcar senha ${p.senha} como pronta`);
    botao.addEventListener("click", async () => {
      botao.disabled = true;
      try { await api(`/api/pedidos/${p.id}/pronto`, { method: "POST" }); }
      catch (e) { botao.disabled = false; mostrarAviso(e.message); }
    });
    cartao.append(botao);
    fila.append(cartao);
  }
}

function desenharChamados(lista) {
  const area = document.getElementById("chamados");
  area.replaceChildren();
  if (!lista.length) return area.append(elemento("p", "vazio", "Nenhuma senha chamada ainda."));
  for (const p of lista) area.append(elemento("span", "chamado", `✓ ${String(p.senha).padStart(3, "0")}`));
}

function mostrarAviso(texto) {
  aviso.textContent = texto;
  aviso.classList.remove("oculto");
  clearTimeout(mostrarAviso.t);
  mostrarAviso.t = setTimeout(() => aviso.classList.add("oculto"), 6000);
}

function tocar() {
  if (!somAtivo) return;
  try {
    audio = audio || new AudioContext();
    const osc = audio.createOscillator();
    osc.frequency.value = 880;
    osc.connect(audio.destination);
    osc.start();
    osc.stop(audio.currentTime + 0.35);
  } catch { /* som indisponível: o aviso visual continua */ }
}

async function recarregar() {
  pendentes = await api("/api/pedidos/pendentes");
  desenharFila();
  desenharChamados(await api("/api/pedidos/chamados"));
}

function conectar() {
  const protocolo = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${protocolo}://${location.host}/ws/cozinha`);
  const status = document.getElementById("conexao");
  ws.onopen = () => { status.classList.add("oculto"); recarregar(); };
  ws.onmessage = (msg) => {
    const evento = JSON.parse(msg.data);
    if (evento.tipo === "novo_pedido") {
      mostrarAviso(`Novo pedido: senha ${String(evento.pedido.senha).padStart(3, "0")}`);
      tocar();
    }
    recarregar();
  };
  ws.onclose = (e) => {
    if (e.code === 4401) { window.location.href = "/"; return; }
    status.classList.remove("oculto");
    setTimeout(conectar, 3000);
  };
}

document.getElementById("som").addEventListener("click", (e) => {
  somAtivo = !somAtivo;
  e.currentTarget.setAttribute("aria-pressed", String(somAtivo));
  e.currentTarget.textContent = somAtivo ? "🔔 Som de aviso ligado" : "🔕 Ativar som de aviso";
  tocar();
});

setInterval(desenharFila, 30000); // atualiza cores de atraso
recarregar().catch(() => {});
conectar();
