"""Autenticação da equipe: hash do PIN, sessões e bloqueio por tentativas."""
import hashlib
import secrets
import time
from dataclasses import dataclass, field

ITERACOES = 600_000
ALGORITMO = "pbkdf2_sha256"


def gerar_hash_pin(pin: str, sal: str | None = None) -> str:
    """Gera o hash PBKDF2-HMAC-SHA256 do PIN no formato algoritmo$iteracoes$sal$hash."""
    sal = sal or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(sal), ITERACOES)
    return f"{ALGORITMO}${ITERACOES}${sal}${dk.hex()}"


def verificar_pin(pin: str, hash_salvo: str) -> bool:
    try:
        algoritmo, iteracoes, sal, esperado = hash_salvo.split("$")
    except ValueError:
        return False
    if algoritmo != ALGORITMO:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(sal), int(iteracoes))
    return secrets.compare_digest(dk.hex(), esperado)


@dataclass
class SessoesEmMemoria:
    """Tokens de sessão aleatórios com expiração. O logout remove o token."""

    duracao_s: int = 12 * 3600
    _sessoes: dict[str, float] = field(default_factory=dict)

    def criar(self) -> str:
        token = secrets.token_urlsafe(32)
        self._sessoes[token] = time.time() + self.duracao_s
        return token

    def valida(self, token: str | None) -> bool:
        if not token or token not in self._sessoes:
            return False
        if self._sessoes[token] < time.time():
            del self._sessoes[token]
            return False
        return True

    def encerrar(self, token: str | None) -> None:
        if token:
            self._sessoes.pop(token, None)


@dataclass
class LimitadorDeLogin:
    """Bloqueia um endereço por alguns minutos após várias tentativas erradas seguidas."""

    max_tentativas: int = 5
    bloqueio_s: int = 5 * 60
    _falhas: dict[str, int] = field(default_factory=dict)
    _bloqueado_ate: dict[str, float] = field(default_factory=dict)

    def bloqueado(self, origem: str) -> bool:
        ate = self._bloqueado_ate.get(origem, 0)
        if ate and ate > time.time():
            return True
        if ate:
            self._bloqueado_ate.pop(origem, None)
            self._falhas.pop(origem, None)
        return False

    def registrar_falha(self, origem: str) -> None:
        self._falhas[origem] = self._falhas.get(origem, 0) + 1
        if self._falhas[origem] >= self.max_tentativas:
            self._bloqueado_ate[origem] = time.time() + self.bloqueio_s

    def registrar_sucesso(self, origem: str) -> None:
        self._falhas.pop(origem, None)
