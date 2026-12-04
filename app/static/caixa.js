import { api, ativarSair, elemento, reais } from "./comum.js";

ativarSair();
const pedido = new Map(); // produto_id -> quantidade
let produtos = [];
let pagamento = null;

const areaProdutos = document.getElementById("produtos");
const areaItens = document.getElementById("itens");
const erro = document.getElementById("erro");

function mostrarErro(texto) {
  erro.textContent = texto;
  erro.classList.toggle("oculto", !texto);
}

function desenharProdutos() {
  areaProdutos.replaceChildren();
  for (const p of produtos) {
    const botao = elemento("button", "produto");
    botao.type = "button";
    const qtd = pedido.get(p.id) || 0;
    botao.setAttribute("aria-label", `${p.nome}, ${reais(p.preco_centavos)}${qtd ? `, ${qtd} no pedido` : ""}`);
    botao.append(elemento("span", "", p.nome), elemento("span", "preco", reais(p.preco_centavos)));
    if (qtd) botao.append(elemento("span", "qtd", String(qtd)));
    botao.addEventListener("click", () => { pedido.set(p.id, qtd + 1); atualizar(); });
    areaProdutos.append(botao);
  }
}

function desenharItens() {
  areaItens.replaceChildren();
  let total = 0;
  for (const [id, qtd] of pedido) {
    const p = produtos.find((x) => x.id === id);
    total += p.preco_centavos * qtd;
    const linha = elemento("div", "linha-item");
    linha.append(elemento("span", "", `${qtd} × ${p.nome}`));
    const menos = elemento("button", "", "−");
    menos.type = "button";
    menos.setAttribute("aria-label", `Remover um ${p.nome}`);
    menos.addEventListener("click", () => {
      if (qtd <= 1) pedido.delete(id); else pedido.set(id, qtd - 1);
      atualizar();
    });
    linha.append(menos);
    areaItens.append(linha);
  }
  if (!pedido.size) areaItens.append(elemento("p", "vazio", "Nenhum produto escolhido."));
  document.getElementById("total").textContent = reais(total);
}

function atualizar() {
  mostrarErro("");
  desenharProdutos();
  desenharItens();
}

document.querySelectorAll("[data-pagamento]").forEach((botao) => {
  botao.addEventListener("click", () => {
    pagamento = botao.dataset.pagamento;
    document.querySelectorAll("[data-pagamento]").forEach((b) =>
      b.setAttribute("aria-pressed", String(b === botao)));
    mostrarErro("");
  });
});

function limpar() {
  pedido.clear();
  pagamento = null;
  document.querySelectorAll("[data-pagamento]").forEach((b) => b.setAttribute("aria-pressed", "false"));
  atualizar();
}
document.getElementById("limpar").addEventListener("click", limpar);

document.getElementById("confirmar").addEventListener("click", async (evento) => {
  if (!pedido.size) return mostrarErro("Escolha ao menos um produto antes de confirmar.");
  if (!pagamento) return mostrarErro("Escolha a forma de pagamento: dinheiro, Pix ou cartão.");
  const botao = evento.currentTarget;
  botao.disabled = true;
  try {
    const itens = [...pedido].map(([produto_id, quantidade]) => ({ produto_id, quantidade }));
    const criado = await api("/api/pedidos", {
      method: "POST", body: JSON.stringify({ itens, forma_pagamento: pagamento }),
    });
    document.getElementById("senha").textContent = String(criado.senha).padStart(3, "0");
    document.getElementById("resumo-senha").textContent =
      `${criado.itens.map((i) => `${i.quantidade} × ${i.nome}`).join(", ")} · ${reais(criado.total_centavos)}`;
    document.getElementById("tela-pedido").classList.add("oculto");
    document.getElementById("tela-senha").classList.remove("oculto");
    document.getElementById("novo").focus();
  } catch (e) {
    mostrarErro(e.message);
  } finally {
    botao.disabled = false;
  }
});

document.getElementById("novo").addEventListener("click", () => {
  limpar();
  document.getElementById("tela-senha").classList.add("oculto");
  document.getElementById("tela-pedido").classList.remove("oculto");
});

api("/api/produtos").then((lista) => { produtos = lista; atualizar(); })
  .catch((e) => mostrarErro(e.message));
