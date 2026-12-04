import { api } from "./comum.js";

const form = document.getElementById("form-login");
const erro = document.getElementById("erro");
form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  erro.classList.add("oculto");
  const pin = document.getElementById("pin").value.trim();
  if (pin.length < 4) {
    erro.textContent = "Digite o PIN completo da equipe.";
    erro.classList.remove("oculto");
    return;
  }
  try {
    await api("/api/login", { method: "POST", body: JSON.stringify({ pin }) });
    window.location.href = "/menu";
  } catch (e) {
    erro.textContent = e.message;
    erro.classList.remove("oculto");
  }
});
