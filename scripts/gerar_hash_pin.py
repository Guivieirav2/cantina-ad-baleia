"""Gera o hash do PIN da equipe para colocar na variável CANTINA_PIN_HASH.

Uso: python scripts/gerar_hash_pin.py
O PIN é digitado sem aparecer na tela e nunca é gravado em arquivo.
"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.security import gerar_hash_pin  # noqa: E402

pin = getpass.getpass("PIN da equipe (mínimo 6 dígitos): ")
if len(pin) < 6 or not pin.isdigit():
    sys.exit("O PIN precisa ter pelo menos 6 dígitos numéricos.")
if getpass.getpass("Repita o PIN: ") != pin:
    sys.exit("Os PINs não conferem.")
print(gerar_hash_pin(pin))
