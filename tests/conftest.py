import os
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

os.environ.setdefault("CANTINA_DB", ":memory:")

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Config  # noqa: E402
from app.main import create_app  # noqa: E402
from app.security import gerar_hash_pin  # noqa: E402

PIN = "246810"
PIN_HASH = gerar_hash_pin(PIN)
FUSO = ZoneInfo("America/Sao_Paulo")


class Relogio:
    def __init__(self):
        self.agora = datetime(2026, 12, 6, 19, 0, 0, tzinfo=FUSO)

    def __call__(self):
        return self.agora


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app(relogio):
    aplicacao = create_app(Config(db_path=":memory:", pin_hash=PIN_HASH, producao=False), relogio)
    repo = aplicacao.state.repo
    repo.inserir_produto("Hambúrguer", "lanche", 1200)
    repo.inserir_produto("Refrigerante lata", "bebida", 600)
    repo.inserir_produto("Pastel", "lanche", 600)
    return aplicacao


@pytest.fixture
def cliente(app):
    return TestClient(app)


@pytest.fixture
def logado(cliente):
    assert cliente.post("/api/login", json={"pin": PIN}).status_code == 200
    return cliente
