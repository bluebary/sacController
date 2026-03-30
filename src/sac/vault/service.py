from __future__ import annotations

import base64
import os
import uuid
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from sac.config import settings


def _get_master_key() -> bytes:
    key_b64 = settings.vault_master_key
    key_bytes = base64.urlsafe_b64decode(key_b64 + "==")
    if len(key_bytes) != 32:
        raise RuntimeError("vault_master_key must be 32 bytes (base64url encoded)")
    return key_bytes


def encrypt_secret(plaintext: str) -> str:
    key = _get_master_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)
    combined = nonce + ciphertext
    return base64.urlsafe_b64encode(combined).decode()


def decrypt_secret(encrypted: str) -> str:
    key = _get_master_key()
    aesgcm = AESGCM(key)
    combined = base64.urlsafe_b64decode(encrypted + "==")
    nonce = combined[:12]
    ciphertext = combined[12:]
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode()


def rotate_master_key(old_key_b64: str, new_key_b64: str, encrypted_values: list[str]) -> list[str]:
    old_key = base64.urlsafe_b64decode(old_key_b64 + "==")
    new_key = base64.urlsafe_b64decode(new_key_b64 + "==")
    if len(old_key) != 32 or len(new_key) != 32:
        raise ValueError("Keys must be 32 bytes")

    old_aesgcm = AESGCM(old_key)
    new_aesgcm = AESGCM(new_key)
    re_encrypted: list[str] = []

    for enc in encrypted_values:
        combined = base64.urlsafe_b64decode(enc + "==")
        nonce = combined[:12]
        ciphertext = combined[12:]
        plaintext = old_aesgcm.decrypt(nonce, ciphertext, None)
        new_nonce = os.urandom(12)
        new_ciphertext = new_aesgcm.encrypt(new_nonce, plaintext, None)
        re_encrypted.append(base64.urlsafe_b64encode(new_nonce + new_ciphertext).decode())

    return re_encrypted
