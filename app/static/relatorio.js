import { api, ativarSair, elemento, reais } from "./comum.js";

ativarSair();
const NOMES = { dinheiro: "Dinheiro", pix: "Pix", cartao: "Cartão" };
const campo = document.getElementById("data");
const hoje = new Date();
campo.value = new Date(hoje.getTime() - hoje.getTimezoneOffset() * 60000).toISOString().slice(0, 10);

function linha(...celulas) {
  const tr = elemento("tr");
  celulas.forEach((c) => tr.append(elemento("td", "", c)));
  return tr;
}

function tempo(segundos) {
  if (segundos === null) return "sem pedidos prontos";
  const m = Math.floor(segundos / 60), s = segundos % 60;
  return `${m} min ${String(s).padStart(2, "0")} s`;
}

async function carregar() {
  const erro = document.getElementById("erro");
  erro.classList.add("oculto");
  try {
    const r = await api(`/api/relatorio?data=${encodeURIComponent(campo.value)}`);
    document.getElementById("n-pedidos").textContent = String(r.total_pedidos);
    document.getElementById("n-total").textContent = reais(r.total_centavos);
    document.getElementById("n-tempo").textContent = tempo(r.tempo_medio_segundos);
    const produtos = document.getElementById("produtos");
    produtos.replaceChildren(...r.por_produto.map((p) => linha(p.nome, String(p.quantidade), reais(p.total_centavos))));
    if (!r.por_produto.length) produtos.append(linha("Nenhuma venda neste dia", "0", reais(0)));
    const pag = document.getElementById("pagamentos");
    pag.replaceChildren(...r.por_pagamento.map((p) => linha(NOMES[p.forma_pagamento], String(p.pedidos), reais(p.total_centavos))));
    if (!r.por_pagamento.length) pag.append(linha("—", "0", reais(0)));
    document.getElementById("resultado").classList.remove("oculto");
  } catch (e) {
    erro.textContent = e.message;
    erro.classList.remove("oculto");
  }
}

document.getElementById("form-data").addEventListener("submit", (e) => { e.preventDefault(); carregar(); });
carregar();
