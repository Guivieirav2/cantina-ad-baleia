"""Regras de negócio da cantina. Não conhecem HTTP nem SQL."""
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

from .repository import Repositorio

FORMAS_PAGAMENTO = ("dinheiro", "pix", "cartao")


class ErroDeNegocio(Exception):
    """Erro com mensagem que pode ser mostrada ao voluntário."""


class ServicoPedidos:
    def __init__(self, repo: Repositorio, fuso: str = "America/Sao_Paulo",
                 relogio: Callable[[], datetime] | None = None):
        self.repo = repo
        self.fuso = ZoneInfo(fuso)
        self.relogio = relogio or (lambda: datetime.now(self.fuso))

    def _agora(self) -> datetime:
        return self.relogio()

    def criar_pedido(self, itens: list[dict], forma_pagamento: str) -> dict:
        if forma_pagamento not in FORMAS_PAGAMENTO:
            raise ErroDeNegocio("Escolha a forma de pagamento: dinheiro, Pix ou cartão.")
        quantidades: dict[int, int] = {}
        for item in itens:
            if item["quantidade"] <= 0:
                raise ErroDeNegocio("A quantidade de cada produto deve ser maior que zero.")
            quantidades[item["produto_id"]] = quantidades.get(item["produto_id"], 0) + item["quantidade"]
        if not quantidades:
            raise ErroDeNegocio("Escolha ao menos um produto antes de confirmar.")

        produtos = self.repo.buscar_produtos(list(quantidades))
        linhas, total = [], 0
        for pid, qtd in quantidades.items():
            produto = produtos.get(pid)
            if produto is None or not produto["ativo"]:
                raise ErroDeNegocio("Um dos produtos está indisponível. Atualize o cardápio e tente de novo.")
            linhas.append((pid, qtd, produto["preco_centavos"]))
            total += qtd * produto["preco_centavos"]

        agora = self._agora()
        return self.repo.gravar_pedido(
            data=agora.date().isoformat(),
            forma_pagamento=forma_pagamento,
            total_centavos=total,
            criado_em=agora.isoformat(timespec="seconds"),
            itens=linhas,
        )

    def pendentes(self) -> list[dict]:
        return self.repo.listar_pedidos(self._agora().date().isoformat(), "pendente")

    def chamados(self, limite: int = 8) -> list[dict]:
        return self.repo.listar_pedidos(self._agora().date().isoformat(), "pronto")[:limite]

    def marcar_pronto(self, pedido_id: int) -> dict:
        pedido = self.repo.buscar_pedido(pedido_id)
        if pedido is None:
            raise ErroDeNegocio("Pedido não encontrado.")
        if pedido["status"] == "pendente":
            self.repo.marcar_pronto(pedido_id, self._agora().isoformat(timespec="seconds"))
        return self.repo.buscar_pedido(pedido_id)

    def relatorio(self, data: str) -> dict:
        resumo = self.repo.resumo_do_dia(data)
        segundos = [
            (datetime.fromisoformat(fim) - datetime.fromisoformat(inicio)).total_seconds()
            for inicio, fim in resumo.pop("tempos")
        ]
        resumo["data"] = data
        resumo["total_centavos"] = sum(p["total_centavos"] for p in resumo["por_pagamento"])
        resumo["tempo_medio_segundos"] = round(sum(segundos) / len(segundos)) if segundos else None
        return resumo
