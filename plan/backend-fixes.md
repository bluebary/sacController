# Backend Fix Plan for Unimplemented Features

> **Related Document**: `Document/issue.md`
> **Goal**: Expand the backend API and data models to properly support features missing from the frontend (Server Import, Vault Secret mapping, and displaying the last password change date).

---

## 1. Implement Bulk Server Import API (JSON, CSV, XLSX)

Currently, the system only supports registering servers one by one. A bulk insert API is required to allow uploading a file to register multiple servers simultaneously.

> **Note**: `openpyxl` is already included in `pyproject.toml` — no dependency changes needed.

### Tasks
1. **New Router Endpoint (`src/sac/assets/router.py`)**
   - Create a `POST /api/assets/servers/import` endpoint.
   - Utilize `fastapi.UploadFile` to handle file uploads.
2. **File Parsing & Business Logic (`src/sac/assets/service.py`)**
   - Implement conditional parsing based on the file extension (`csv`, `json`, `xlsx`).
   - Transform the parsed row data into the `ServerCreate` schema format.
   - Add logic to handle cases where a specified `Group` or `Tag` doesn't exist (e.g., dynamically create them or return a validation error).
   - Use `session.add_all()` for safe batch insertion within a single transaction.

---

## 2. Utilize Secret Keys from Password Vault

Instead of manually entering an account password or SSH key, it should be possible to reference an existing `VaultSecret`.

### Tasks
1. **Schema Updates (`src/sac/assets/schemas.py`)**
   - Add `"vault"` to the literal options in the `auth_type` field of `ServerAccountCreate`: `Literal["password", "key", "vault"]`.
   - When `auth_type` is `"vault"`, the `credential` field should be optional (empty or omitted). Instead, a new `vault_secret_id: uuid.UUID | None = None` field is used to reference the `VaultSecret`.
   - Add a Pydantic `model_validator` to enforce: if `auth_type == "vault"` then `vault_secret_id` is required and `credential` is ignored; otherwise `credential` is required.
2. **Model Updates (`src/sac/assets/models.py`)**
   - Add a `vault_secret_id: Mapped[uuid.UUID | None]` field to the `ServerAccount` model with a foreign key to `vault_secrets.id`.
   - Add a `vault_secret` relationship for eager loading.
   - Run Alembic migration: `alembic revision --autogenerate -m "Add vault_secret_id to server_accounts"`.
3. **Authentication Pipeline Fix (`src/sac/proxy/ssh.py`, `rdp.py`, `telnet.py`)**
   - When the proxy establishes a session to the target server: if `account.auth_type == "vault"`, load the linked `VaultSecret` via `vault_secret_id`, decrypt the secret value using `VaultService`, and use it as the password or SSH key.
   - Centralize this credential resolution logic in a shared helper (e.g., `src/sac/proxy/credential.py`) to avoid duplication across proxy types.

---

## 3. Display Last Password Change Date

Currently, the frontend only tracks when an account was created (`created_at`), meaning it has no way to show when the password was last changed (rotated).

### Tasks
1. **Model Updates (`src/sac/assets/models.py`)**
   - Add a `credential_updated_at: Mapped[datetime | None]` field to the `ServerAccount` model.
   - This field is updated whenever the credential is changed — either manually via API or automatically by the rotation scheduler.
   - Run Alembic migration: `alembic revision --autogenerate -m "Add credential_updated_at to server_accounts"`.
2. **Schema Updates (`src/sac/assets/schemas.py`)**
   - Add a `credential_updated_at: datetime | None = None` field to `ServerAccountResponse`.
3. **Service Logic Updates (`src/sac/assets/service.py`)**
   - In account creation/update logic, set `credential_updated_at = datetime.utcnow()` whenever the credential value changes.
   - In the rotation scheduler (`src/sac/vault/rotation.py`), also update `credential_updated_at` after a successful rotation.
