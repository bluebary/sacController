from __future__ import annotations

from sac.assets.models import ServerAccount
from sac.assets.service import decrypt_credential
from sac.vault.service import decrypt_secret


async def resolve_credential(account: ServerAccount) -> str:
    """ServerAccount로부터 실제 credential 문자열을 반환한다.

    - auth_type == "vault": vault_secret.encrypted_value를 AES-GCM으로 복호화
    - 그 외: encrypted_credential을 Fernet으로 복호화
    """
    if account.auth_type == "vault":
        if account.vault_secret is None:
            raise RuntimeError(
                f"ServerAccount {account.id} has auth_type='vault' but vault_secret is not loaded"
            )
        return decrypt_secret(account.vault_secret.encrypted_value)
    return decrypt_credential(account.encrypted_credential)
