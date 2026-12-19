"""Small private staging dumps only. Keys come from a separate secret store."""
import secrets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

EXCLUDE = ("login_sessions", "stage_codes", "stage_limits")
CONTEXT = b"migramind-stage-010-v1"


def seal(dump: bytes, key: bytes):
    if len(key) != 32 or not dump.startswith(b"PGDMP"):
        raise ValueError("Expected custom dump and 256-bit key")
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(key).encrypt(nonce, dump, CONTEXT)


def unseal(blob: bytes, key: bytes):
    if len(key) != 32:
        raise ValueError("Expected 256-bit key")
    return AESGCM(key).decrypt(blob[:12], blob[12:], CONTEXT)
