"""Camada de dados: única parte do sistema que executa SQL (sempre com parâmetros)."""
import sqlite3
from contextlib import contextmanager

ESQUEMA = """
CREATE TABLE IF NOT EXISTS produto (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL CHECK (categoria IN ('lanche', 'bebida')),
    preco_centavos INTEGER NOT NULL CHECK (preco_centavos > 0),
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1))
);
CREATE TABLE IF NOT EXISTS pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL,
    senha INTEGER NOT NULL,
    forma_pagamento TEXT NOT NULL CHECK (forma_pagamento IN ('dinheiro', 'pix', 'cartao')),
    total_centavos INTEGER NOT NULL CHECK (total_centavos > 0),
    status TEXT NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente', 'pronto')),
    criado_em TEXT NOT NULL,
    pronto_em TEXT,
    UNIQUE (data, senha)
);
CREATE TABLE IF NOT EXISTS item_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER NOT NULL REFERENCES pedido(id),
    produto_id INTEGER NOT NULL REFERENCES produto(id),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario_centavos INTEGER NOT NULL CHECK (preco_unitario_centavos > 0)
);
CREATE INDEX IF NOT EXISTS idx_pedido_data_status ON pedido (data, status);
"""


class Repositorio:
    def __init__(self, caminho: str):
        self.caminho = caminho
        self._mem = None
        if caminho == ":memory:":
            self._mem = self._abrir()
        with self.conexao() as con:
            con.executescript(ESQUEMA)

    def _abrir(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.caminho, check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    @contextmanager
    def conexao(self):
        con = self._mem or self._abrir()
        try:
            with con:
                yield con
        finally:
            if self._mem is None:
                con.close()

    # ---- produtos -------------------------------------------------------
    def inserir_produto(self, nome: str, categoria: str, preco_centavos: int) -> int:
        with self.conexao() as con:
            cur = con.execute(
                "INSERT INTO produto (nome, categoria, preco_centavos) VALUES (?, ?, ?)",
                (nome, categoria, preco_centavos),
            )
            return cur.lastrowid

    def listar_produtos_ativos(self) -> list[dict]:
        with self.conexao() as con:
            linhas = con.execute(
                "SELECT id, nome, categoria, preco_centavos FROM produto "
                "WHERE ativo = 1 ORDER BY categoria DESC, nome"
            ).fetchall()
        return [dict(l) for l in linhas]

    def buscar_produtos(self, ids: list[int]) -> dict[int, dict]:
        if not ids:
            return {}
        marcadores = ",".join("?" for _ in ids)
        with self.conexao() as con:
            linhas = con.execute(
                f"SELECT id, nome, preco_centavos, ativo FROM produto WHERE id IN ({marcadores})",
                ids,
            ).fetchall()
        return {l["id"]: dict(l) for l in linhas}

    def definir_ativo(self, produto_id: int, ativo: bool) -> bool:
        with self.conexao() as con:
            cur = con.execute("UPDATE produto SET ativo = ? WHERE id = ?", (int(ativo), produto_id))
            return cur.rowcount == 1

    # ---- pedidos --------------------------------------------------------
    def gravar_pedido(self, data: str, forma_pagamento: str, total_centavos: int,
                      criado_em: str, itens: list[tuple[int, int, int]]) -> dict:
        """Grava pedido e itens na mesma transação e devolve o pedido com a senha do dia."""
        with self.conexao() as con:
            proxima = con.execute(
                "SELECT COALESCE(MAX(senha), 0) + 1 FROM pedido WHERE data = ?", (data,)
            ).fetchone()[0]
            cur = con.execute(
                "INSERT INTO pedido (data, senha, forma_pagamento, total_centavos, criado_em) "
                "VALUES (?, ?, ?, ?, ?)",
                (data, proxima, forma_pagamento, total_centavos, criado_em),
            )
            pedido_id = cur.lastrowid
            con.executemany(
                "INSERT INTO item_pedido (pedido_id, produto_id, quantidade, preco_unitario_centavos) "
                "VALUES (?, ?, ?, ?)",
                [(pedido_id, pid, qtd, preco) for pid, qtd, preco in itens],
            )
        return self.buscar_pedido(pedido_id)

    def buscar_pedido(self, pedido_id: int) -> dict | None:
        with self.conexao() as con:
            p = con.execute("SELECT * FROM pedido WHERE id = ?", (pedido_id,)).fetchone()
            if p is None:
                return None
            itens = con.execute(
                "SELECT pr.nome, i.quantidade FROM item_pedido i "
                "JOIN produto pr ON pr.id = i.produto_id WHERE i.pedido_id = ? ORDER BY i.id",
                (pedido_id,),
            ).fetchall()
        pedido = dict(p)
        pedido["itens"] = [dict(i) for i in itens]
        return pedido

    def listar_pedidos(self, data: str, status: str) -> list[dict]:
        ordem = "criado_em" if status == "pendente" else "pronto_em DESC"
        with self.conexao() as con:
            ids = [r[0] for r in con.execute(
                f"SELECT id FROM pedido WHERE data = ? AND status = ? ORDER BY {ordem}",
                (data, status),
            )]
        return [self.buscar_pedido(i) for i in ids]

    def marcar_pronto(self, pedido_id: int, pronto_em: str) -> bool:
        with self.conexao() as con:
            cur = con.execute(
                "UPDATE pedido SET status = 'pronto', pronto_em = ? WHERE id = ? AND status = 'pendente'",
                (pronto_em, pedido_id),
            )
            return cur.rowcount == 1

    # ---- relatório ------------------------------------------------------
    def resumo_do_dia(self, data: str) -> dict:
        with self.conexao() as con:
            total_pedidos = con.execute(
                "SELECT COUNT(*) FROM pedido WHERE data = ?", (data,)
            ).fetchone()[0]
            por_pagamento = con.execute(
                "SELECT forma_pagamento, COUNT(*) AS pedidos, SUM(total_centavos) AS total_centavos "
                "FROM pedido WHERE data = ? GROUP BY forma_pagamento ORDER BY forma_pagamento",
                (data,),
            ).fetchall()
            por_produto = con.execute(
                "SELECT pr.nome, SUM(i.quantidade) AS quantidade, "
                "SUM(i.quantidade * i.preco_unitario_centavos) AS total_centavos "
                "FROM item_pedido i JOIN pedido p ON p.id = i.pedido_id "
                "JOIN produto pr ON pr.id = i.produto_id WHERE p.data = ? "
                "GROUP BY pr.id ORDER BY quantidade DESC, pr.nome",
                (data,),
            ).fetchall()
            tempos = con.execute(
                "SELECT criado_em, pronto_em FROM pedido WHERE data = ? AND pronto_em IS NOT NULL",
                (data,),
            ).fetchall()
        return {
            "total_pedidos": total_pedidos,
            "por_pagamento": [dict(r) for r in por_pagamento],
            "por_produto": [dict(r) for r in por_produto],
            "tempos": [(r["criado_em"], r["pronto_em"]) for r in tempos],
        }
