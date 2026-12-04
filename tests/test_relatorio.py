from datetime import timedelta

from tests.test_pedidos import pedir


def test_relatorio_confere_com_a_soma_manual(logado, relogio):
    a = pedir(logado, [(1, 2), (2, 1)], "pix").json()       # 30,00
    b = pedir(logado, [(1, 1)], "dinheiro").json()           # 12,00
    pedir(logado, [(3, 3)], "pix")                           # 18,00
    relogio.agora += timedelta(minutes=6)
    logado.post(f"/api/pedidos/{a['id']}/pronto")
    relogio.agora += timedelta(minutes=2)
    logado.post(f"/api/pedidos/{b['id']}/pronto")

    r = logado.get("/api/relatorio", params={"data": "2026-12-06"}).json()
    assert r["total_pedidos"] == 3
    assert r["total_centavos"] == 6000
    assert {p["forma_pagamento"]: p["total_centavos"] for p in r["por_pagamento"]} == {
        "dinheiro": 1200, "pix": 4800}
    assert {p["nome"]: p["quantidade"] for p in r["por_produto"]} == {
        "Hambúrguer": 3, "Pastel": 3, "Refrigerante lata": 1}
    assert r["tempo_medio_segundos"] == (6 * 60 + 8 * 60) // 2


def test_dia_sem_vendas_mostra_zeros(logado):
    r = logado.get("/api/relatorio", params={"data": "2026-01-01"}).json()
    assert r["total_pedidos"] == 0 and r["total_centavos"] == 0
    assert r["por_produto"] == [] and r["tempo_medio_segundos"] is None


def test_preco_antigo_e_preservado_no_historico(app, logado):
    pedir(logado, [(1, 1)])
    with app.state.repo.conexao() as con:
        con.execute("UPDATE produto SET preco_centavos = 1500 WHERE id = 1")
    r = logado.get("/api/relatorio", params={"data": "2026-12-06"}).json()
    assert r["total_centavos"] == 1200
