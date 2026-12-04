"""Aplicação web: rotas HTTP, WebSocket da cozinha e cabeçalhos de segurança."""
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import Config, carregar_config
from .repository import Repositorio
from .security import LimitadorDeLogin, SessoesEmMemoria, verificar_pin
from .services import ErroDeNegocio, ServicoPedidos

STATIC = Path(__file__).parent / "static"
COOKIE = "cantina_sessao"
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self' ws: wss:; manifest-src 'self'; frame-ancestors 'none'; base-uri 'self'"
)


class Login(BaseModel):
    pin: str = Field(min_length=4, max_length=12)


class ItemPedido(BaseModel):
    produto_id: int = Field(gt=0)
    quantidade: int = Field(gt=0, le=50)


class NovoPedido(BaseModel):
    itens: list[ItemPedido] = Field(max_length=30)
    forma_pagamento: Literal["dinheiro", "pix", "cartao"]


class Cozinha:
    """Mantém as telas da cozinha conectadas e avisa todas quando algo muda."""

    def __init__(self):
        self.conexoes: set[WebSocket] = set()

    async def avisar(self, evento: dict) -> None:
        for ws in list(self.conexoes):
            try:
                await ws.send_json(evento)
            except Exception:
                self.conexoes.discard(ws)


def create_app(config: Config | None = None, relogio=None) -> FastAPI:
    config = config or carregar_config()
    app = FastAPI(
        title="Cantina AD Catedral Baleia",
        docs_url=None if config.producao else "/docs",
        redoc_url=None,
        openapi_url=None if config.producao else "/openapi.json",
    )
    repo = Repositorio(config.db_path)
    servico = ServicoPedidos(repo, config.fuso, relogio)
    sessoes = SessoesEmMemoria()
    limitador = LimitadorDeLogin()
    cozinha = Cozinha()
    app.state.repo, app.state.servico, app.state.sessoes = repo, servico, sessoes

    @app.middleware("http")
    async def cabecalhos_seguranca(request: Request, call_next):
        resposta = await call_next(request)
        resposta.headers["Content-Security-Policy"] = CSP
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["Referrer-Policy"] = "no-referrer"
        return resposta

    @app.exception_handler(RequestValidationError)
    async def dados_invalidos(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={
            "detail": "Dados inválidos. Confira os produtos, as quantidades e a forma de pagamento."})

    @app.exception_handler(ErroDeNegocio)
    async def erro_negocio(request: Request, exc: ErroDeNegocio):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(Exception)
    async def erro_interno(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={
            "detail": "Algo deu errado. Tente de novo; se continuar, use a ficha de papel."})

    def exigir_sessao(request: Request) -> str:
        token = request.cookies.get(COOKIE)
        if not sessoes.valida(token):
            raise HTTPException(status_code=401, detail="Faça login com o PIN da equipe.")
        return token

    # ---- autenticação ---------------------------------------------------
    @app.post("/api/login")
    def login(dados: Login, request: Request, response: Response):
        origem = request.client.host if request.client else "desconhecido"
        if limitador.bloqueado(origem):
            raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde 5 minutos.")
        if not config.pin_hash or not verificar_pin(dados.pin, config.pin_hash):
            limitador.registrar_falha(origem)
            raise HTTPException(status_code=401, detail="PIN incorreto.")
        limitador.registrar_sucesso(origem)
        response.set_cookie(COOKIE, sessoes.criar(), httponly=True, samesite="strict",
                            secure=config.producao, max_age=sessoes.duracao_s)
        return {"ok": True}

    @app.post("/api/logout")
    def logout(request: Request, response: Response):
        sessoes.encerrar(request.cookies.get(COOKIE))
        response.delete_cookie(COOKIE)
        return {"ok": True}

    # ---- cardápio e pedidos ---------------------------------------------
    @app.get("/api/produtos")
    def produtos(_=Depends(exigir_sessao)):
        return repo.listar_produtos_ativos()

    @app.post("/api/pedidos", status_code=201)
    async def criar_pedido(dados: NovoPedido, _=Depends(exigir_sessao)):
        pedido = servico.criar_pedido([i.model_dump() for i in dados.itens], dados.forma_pagamento)
        await cozinha.avisar({"tipo": "novo_pedido", "pedido": pedido})
        return pedido

    @app.get("/api/pedidos/pendentes")
    def pendentes(_=Depends(exigir_sessao)):
        return servico.pendentes()

    @app.get("/api/pedidos/chamados")
    def chamados(_=Depends(exigir_sessao)):
        return servico.chamados()

    @app.post("/api/pedidos/{pedido_id}/pronto")
    async def pronto(pedido_id: int, _=Depends(exigir_sessao)):
        pedido = servico.marcar_pronto(pedido_id)
        await cozinha.avisar({"tipo": "pedido_pronto", "pedido": pedido})
        return pedido

    @app.get("/api/relatorio")
    def relatorio(data: date | None = None, _=Depends(exigir_sessao)):
        dia = (data or servico._agora().date()).isoformat()
        return servico.relatorio(dia)

    # ---- tempo real -----------------------------------------------------
    @app.websocket("/ws/cozinha")
    async def ws_cozinha(ws: WebSocket):
        if not sessoes.valida(ws.cookies.get(COOKIE)):
            await ws.close(code=4401)
            return
        await ws.accept()
        cozinha.conexoes.add(ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            cozinha.conexoes.discard(ws)

    # ---- páginas --------------------------------------------------------
    def pagina(nome: str, protegida: bool = True):
        def rota(request: Request):
            if protegida and not sessoes.valida(request.cookies.get(COOKIE)):
                return RedirectResponse("/", status_code=303)
            return FileResponse(STATIC / f"{nome}.html")
        return rota

    app.get("/", include_in_schema=False)(pagina("index", protegida=False))
    for nome in ("menu", "caixa", "cozinha", "relatorio"):
        app.get(f"/{nome}", include_in_schema=False)(pagina(nome))

    @app.get("/sw.js", include_in_schema=False)
    def service_worker():
        return FileResponse(STATIC / "sw.js", media_type="application/javascript")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app()
