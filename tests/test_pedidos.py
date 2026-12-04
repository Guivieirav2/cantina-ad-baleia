from datetime import timedelta


def pedir(cliente, itens, pagamento="pix"):
    return cliente.post("/api/pedidos", json={
        "itens": [{"produto_id": p, "quantidade": q} for p, q in itens],
        "forma_pagamento": pagamento,
    })


def test_cria_pedido_com_total_calculado_no_servidor(logado):
    r = pedir(logado, [(1, 2), (2, 1)])
    assert r.status_code == 201
    pedido = r.json()
    assert pedido["total_centavos"] == 2 * 1200 + 600
    assert pedido["status"] == "pendente"
    assert pedido["itens"] == [{"nome": "Hambúrguer", "quantidade": 2},
                               {"nome": "Refrigerante lata", "quantidade": 1}]


def test_pedido_vazio_e_recusado_com_mensagem(logado):
    r = pedir(logado, [])
    assert r.status_code == 400
    assert "ao menos um produto" in r.json()["detail"]


def test_produto_inexistente_ou_inativo_e_recusado(app, logado):
    assert pedir(logado, [(99, 1)]).status_code == 400
    app.state.repo.definir_ativo(3, False)
    assert pedir(logado, [(3, 1)]).status_code == 400


def test_quantidade_invalida_e_recusada(logado):
    assert pedir(logado, [(1, 0)]).status_code == 422


def test_senha_sequencial_e_reinicia_no_dia_seguinte(logado, relogio):
    senhas = [pedir(logado, [(1, 1)]).json()["senha"] for _ in range(3)]
    assert senhas == [1, 2, 3]
    relogio.agora += timedelta(days=1)
    assert pedir(logado, [(1, 1)]).json()["senha"] == 1


def test_cozinha_ve_pendentes_em_ordem_de_chegada(logado, relogio):
    pedir(logado, [(1, 1)])
    relogio.agora += timedelta(minutes=1)
    pedir(logado, [(2, 1)])
    fila = logado.get("/api/pedidos/pendentes").json()
    assert [p["senha"] for p in fila] == [1, 2]


def test_marcar_pronto_tira_da_fila_e_registra_horario(logado, relogio):
    pedido = pedir(logado, [(1, 1)]).json()
    relogio.agora += timedelta(minutes=7)
    r = logado.post(f"/api/pedidos/{pedido['id']}/pronto")
    assert r.status_code == 200 and r.json()["status"] == "pronto"
    horario = r.json()["pronto_em"]
    assert logado.get("/api/pedidos/pendentes").json() == []
    assert [p["senha"] for p in logado.get("/api/pedidos/chamados").json()] == [1]
    relogio.agora += timedelta(minutes=5)
    assert logado.post(f"/api/pedidos/{pedido['id']}/pronto").json()["pronto_em"] == horario


def test_marcar_pronto_de_pedido_inexistente(logado):
    assert logado.post("/api/pedidos/999/pronto").status_code == 400


def test_websocket_recebe_novo_pedido_em_tempo_real(logado):
    with logado.websocket_connect("/ws/cozinha") as ws:
        pedir(logado, [(1, 1)])
        evento = ws.receive_json()
    assert evento["tipo"] == "novo_pedido"
    assert evento["pedido"]["senha"] == 1


def test_websocket_sem_sessao_e_fechado(cliente):
    from starlette.websockets import WebSocketDisconnect
    import pytest
    with pytest.raises(WebSocketDisconnect) as erro:
        with cliente.websocket_connect("/ws/cozinha") as ws:
            ws.receive_json()
    assert erro.value.code == 4401
