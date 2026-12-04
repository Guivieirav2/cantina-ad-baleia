"""Configurações lidas de variáveis de ambiente (nada sensível fica no código)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    db_path: str
    pin_hash: str
    producao: bool
    fuso: str = "America/Sao_Paulo"


def carregar_config() -> Config:
    return Config(
        db_path=os.environ.get("CANTINA_DB", "cantina.db"),
        pin_hash=os.environ.get("CANTINA_PIN_HASH", ""),
        producao=os.environ.get("CANTINA_ENV", "dev") == "producao",
    )
