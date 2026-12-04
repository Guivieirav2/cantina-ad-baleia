"""Cria pedidos fictícios do dia para treinamento e para o teste de validação (tarefa T3).

Gera três pedidos pendentes, sendo o primeiro com mais de 10 minutos de espera,
para que a tela da Cozinha mostre um pedido "Atrasado". Não usa dados pessoais.

Uso: CANTINA_DB=cantina_teste.db python scripts/dados_demonstracao.py
Atenção: use um banco de teste, nunca o banco com as vendas reais.
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.repository import Repositorio  # noqa: E402
from app.services import ServicoPedidos  # noqa: E402

repo = Repositorio(os.environ.get("CANTINA_DB", "cantina_teste.db"))
ids = {p["nome"]: p["id"] for p in repo.listar_produtos_ativos()}
if not ids:
    sys.exit("Cadastre o cardápio antes: python scripts/cardapio_inicial.py")

agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
pedidos = [
    (12, [("Hambúrguer", 2), ("Refrigerante lata", 1)], "pix"),
    (3, [("Cachorro-quente", 1), ("Suco natural", 1)], "dinheiro"),
    (1, [("Pastel", 2), ("Água mineral", 1)], "cartao"),
]
for minutos_atras, itens, pagamento in pedidos:
    servico = ServicoPedidos(repo, relogio=lambda m=minutos_atras: agora - timedelta(minutes=m))
    pedido = servico.criar_pedido(
        [{"produto_id": ids[nome], "quantidade": qtd} for nome, qtd in itens], pagamento)
    print(f"Senha {pedido['senha']:03d} criada há {minutos_atras} min")
