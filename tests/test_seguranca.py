from app.security import gerar_hash_pin, verificar_pin
from tests.conftest import PIN, PIN_HASH


def test_hash_nao_contem_o_pin_e_usa_pbkdf2():
    assert PIN not in PIN_HASH
    assert PIN_HASH.startswith("pbkdf2_sha256$600000$")


def test_mesmo_pin_gera_hashes_diferentes_por_causa_do_sal():
    assert gerar_hash_pin(PIN) != gerar_hash_pin(PIN)


def test_verificar_pin():
    assert verificar_pin(PIN, PIN_HASH)
    assert not verificar_pin("000000", PIN_HASH)
    assert not verificar_pin(PIN, "formato-invalido")


def test_login_valido_e_invalido(cliente):
    assert cliente.post("/api/login", json={"pin": "999999"}).status_code == 401
    r = cliente.post("/api/login", json={"pin": PIN})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie


def test_operacao_sem_sessao_e_recusada(cliente):
    assert cliente.get("/api/produtos").status_code == 401
    r = cliente.post("/api/pedidos", json={"itens": [{"produto_id": 1, "quantidade": 1}],
                                           "forma_pagamento": "pix"})
    assert r.status_code == 401


def test_paginas_protegidas_redirecionam_para_login(cliente):
    r = cliente.get("/caixa", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"


def test_bloqueio_apos_cinco_tentativas_erradas(cliente):
    for _ in range(5):
        assert cliente.post("/api/login", json={"pin": "111111"}).status_code == 401
    assert cliente.post("/api/login", json={"pin": PIN}).status_code == 429


def test_logout_invalida_a_sessao(logado):
    token = logado.cookies.get("cantina_sessao")
    assert logado.post("/api/logout").status_code == 200
    logado.cookies.set("cantina_sessao", token)
    assert logado.get("/api/produtos").status_code == 401


def test_cabecalhos_de_seguranca(cliente):
    r = cliente.get("/")
    assert "script-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"


def test_injecao_sql_e_recusada_e_tabela_continua_existindo(logado):
    r = logado.post("/api/pedidos", json={"itens": [{"produto_id": 1, "quantidade": 1}],
                                          "forma_pagamento": "pix'; DROP TABLE pedido;--"})
    assert r.status_code == 422
    r = logado.post("/api/pedidos", json={"itens": [{"produto_id": "1 OR 1=1", "quantidade": 1}],
                                          "forma_pagamento": "pix"})
    assert r.status_code == 422
    assert logado.get("/api/pedidos/pendentes").status_code == 200


def test_erro_interno_nao_expoe_detalhes(app, monkeypatch):
    from fastapi.testclient import TestClient
    cliente = TestClient(app, raise_server_exceptions=False)
    cliente.post("/api/login", json={"pin": PIN})

    def quebra(*a, **k):
        raise RuntimeError("segredo interno: tabela pedido")
    monkeypatch.setattr(app.state.servico, "pendentes", quebra)
    r = cliente.get("/api/pedidos/pendentes")
    assert r.status_code == 500
    assert "segredo" not in r.text and "Traceback" not in r.text
