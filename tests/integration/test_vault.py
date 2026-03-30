"""T4-3: 비밀번호 볼트 통합 테스트"""
import base64
import os
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration]


# ── 암호화 서비스 단위 테스트 ──────────────────────────────────────────────

def _make_test_key() -> str:
    """테스트용 32바이트 키 생성 (base64url)."""
    raw = os.urandom(32)
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def test_encrypt_decrypt_roundtrip() -> None:
    from unittest.mock import patch
    from sac.vault.service import decrypt_secret, encrypt_secret

    key = _make_test_key()
    with patch("sac.vault.service.settings") as mock_settings:
        mock_settings.vault_master_key = key
        encrypted = encrypt_secret("supersecret")
        assert encrypted != "supersecret"
        decrypted = decrypt_secret(encrypted)
    assert decrypted == "supersecret"


def test_encrypt_produces_different_ciphertext() -> None:
    from unittest.mock import patch
    from sac.vault.service import encrypt_secret

    key = _make_test_key()
    with patch("sac.vault.service.settings") as mock_settings:
        mock_settings.vault_master_key = key
        enc1 = encrypt_secret("same_value")
        enc2 = encrypt_secret("same_value")
    # nonce가 랜덤이므로 매번 다른 암호문
    assert enc1 != enc2


def test_rotate_master_key() -> None:
    from unittest.mock import patch
    from sac.vault.service import decrypt_secret, encrypt_secret, rotate_master_key

    old_key = _make_test_key()
    new_key = _make_test_key()

    with patch("sac.vault.service.settings") as mock_settings:
        mock_settings.vault_master_key = old_key
        encrypted = encrypt_secret("secret_value")

    re_encrypted_list = rotate_master_key(old_key, new_key, [encrypted])
    assert len(re_encrypted_list) == 1

    # 새 키로 복호화 검증
    with patch("sac.vault.service.settings") as mock_settings:
        mock_settings.vault_master_key = new_key
        decrypted = decrypt_secret(re_encrypted_list[0])
    assert decrypted == "secret_value"


def test_invalid_key_length_raises() -> None:
    import base64
    from sac.vault.service import rotate_master_key

    # 유효한 base64url이지만 16바이트 (32바이트 미만)
    short_key = base64.urlsafe_b64encode(b"\x00" * 16).decode().rstrip("=")
    with pytest.raises(ValueError, match="Keys must be 32 bytes"):
        rotate_master_key(short_key, short_key, [])


# ── API 테스트 ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_vault_secret(admin_client: AsyncClient) -> None:
    resp = await admin_client.post("/api/vault/secrets", json={
        "name": "db_password",
        "description": "Production DB password",
        "value": "s3cret_db_password",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "db_password"
    # 값은 응답에 포함되지 않아야 함 (마스킹)
    assert "value" not in data or data.get("value") is None


@pytest.mark.asyncio
async def test_list_vault_secrets_masked(admin_client: AsyncClient) -> None:
    await admin_client.post("/api/vault/secrets", json={
        "name": f"secret_{uuid.uuid4().hex[:6]}",
        "value": "plaintext_value",
    })
    resp = await admin_client.get("/api/vault/secrets")
    assert resp.status_code == 200
    secrets = resp.json()
    for s in secrets:
        assert "value" not in s or s.get("value") is None


@pytest.mark.asyncio
async def test_delete_vault_secret(admin_client: AsyncClient) -> None:
    create = await admin_client.post("/api/vault/secrets", json={
        "name": f"del_secret_{uuid.uuid4().hex[:6]}",
        "value": "to_be_deleted",
    })
    secret_id = create.json()["id"]
    resp = await admin_client.delete(f"/api/vault/secrets/{secret_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_vault_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/vault/secrets")
    assert resp.status_code == 403
