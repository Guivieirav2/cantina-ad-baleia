"""Cadastra o cardápio inicial da cantina no banco (rodar uma vez na instalação).

Os preços abaixo são exemplos e devem ser ajustados com a responsável pela cantina.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.repository import Repositorio  # noqa: E402

CARDAPIO = [
    ("Hambúrguer", "lanche", 1200),
    ("Cachorro-quente", "lanche", 800),
    ("Misto quente", "lanche", 700),
    ("Pastel", "lanche", 600),
    ("Refrigerante lata", "bebida", 600),
    ("Suco natural", "bebida", 700),
    ("Água mineral", "bebida", 400),
]

repo = Repositorio(os.environ.get("CANTINA_DB", "cantina.db"))
existentes = {p["nome"] for p in repo.listar_produtos_ativos()}
for nome, categoria, preco in CARDAPIO:
    if nome not in existentes:
        repo.inserir_produto(nome, categoria, preco)
print(f"{len(repo.listar_produtos_ativos())} produtos ativos no cardápio.")
