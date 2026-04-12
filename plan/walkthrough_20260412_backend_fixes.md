# Walkthrough — Backend Fix (issue.md 미구현 기능 보완)

> **실행일**: 2026-04-12
> **참조 문서**: `plan/backend-fixes.md`, `Document/issue.md`

---

## 구현 결과 요약

`issue.md`에 기재된 3가지 미구현 백엔드 기능을 전부 구현 완료.

| 기능 | 파일 | 상태 |
|------|------|------|
| 서버 대량 임포트 API | `assets/router.py`, `assets/service.py`, `assets/schemas.py` | ✅ |
| Password Vault 연동 | `assets/models.py`, `assets/schemas.py`, `assets/service.py`, `proxy/credential.py` | ✅ |
| 비밀번호 최종 변경일 | `assets/models.py`, `assets/schemas.py`, `vault/rotation.py` | ✅ |
| Alembic 마이그레이션 | `alembic/versions/005_*.py` | ✅ |

---

## 변경 파일 목록

| 파일 | 변경 유형 | 내용 |
|------|-----------|------|
| `src/sac/assets/models.py` | 수정 | `ServerAccount`에 `vault_secret_id`, `credential_updated_at` 필드 및 `vault_secret` relationship 추가 |
| `src/sac/assets/schemas.py` | 수정 | `ServerAccountCreate`에 vault auth_type + validator, `ServerAccountResponse`에 신규 필드, `ServerImportResponse` 추가 |
| `src/sac/assets/service.py` | 수정 | `create_server_account` vault 분기 처리, 벌크 임포트 함수 추가 |
| `src/sac/assets/router.py` | 수정 | `POST /api/assets/servers/import` 엔드포인트 추가 |
| `src/sac/proxy/credential.py` | 신규 | `resolve_credential()` 공통 헬퍼 |
| `src/sac/proxy/ssh.py` | 수정 | `decrypt_credential` → `resolve_credential` 교체 |
| `src/sac/proxy/rdp.py` | 수정 | `decrypt_credential` → `resolve_credential` 교체 |
| `src/sac/proxy/telnet.py` | 수정 | 사용하지 않는 `decrypt_credential` import 제거 |
| `src/sac/vault/rotation.py` | 수정 | 로테이션 성공 시 `credential_updated_at` 갱신 |
| `alembic/versions/005_*.py` | 신규 | `server_accounts` 테이블에 신규 컬럼 추가 마이그레이션 |

---

## 핵심 기술 결정

### 1. vault auth_type 처리 방식

`credential` 필드 재활용 대신 전용 `vault_secret_id` FK 컬럼을 추가하여 역할을 명확히 분리했다.
Pydantic `model_validator`로 입력 검증을 강제하여 "vault 타입인데 vault_secret_id 미제공" 같은 상황을 API 레이어에서 즉시 차단한다.

vault 타입 계정의 `encrypted_credential`은 빈 문자열("")로 저장하며 `nullable=True`로 변경했다.
실제 credential은 항상 `VaultSecret.encrypted_value`에서 AES-GCM으로 복호화해 사용한다.

### 2. 공통 credential 헬퍼 (`proxy/credential.py`)

기존에 `ssh.py`, `rdp.py`가 각각 `decrypt_credential`을 직접 호출하고 있었다.
vault 분기 로직을 각 프록시에 중복 추가하는 대신 `resolve_credential(account)` 단일 함수로 추상화하여 향후 auth_type 추가 시 헬퍼만 수정하면 되도록 했다.

### 3. 벌크 임포트 파싱 전략

- **JSON**: 배열 형태 강제, 비배열 시 즉시 ValueError
- **CSV**: `utf-8-sig` (BOM 포함 Excel 저장 파일 호환)
- **XLSX**: `openpyxl` read-only 모드로 메모리 효율 확보, 첫 행을 헤더로 처리

그룹/태그는 "이름으로 조회 → 없으면 자동 생성" 방식을 채택했다. 행 단위 에러는 수집하여 응답에 포함하므로 일부 행 실패가 전체 트랜잭션을 롤백하지 않는다.

### 4. `credential_updated_at` 갱신 시점

- 계정 생성 시: `create_server_account`에서 `datetime.now(timezone.utc)` 세팅
- 자동 로테이션 시: `vault/rotation.py`의 `rotate_account_password`에서 갱신
- 수동 credential 변경 API는 아직 없으므로 추가 시 해당 서비스 함수에 동일하게 갱신 필요

---

## 발생 문제 및 해결

### 문제 1: Alembic autogenerate 불가 (DB 미접속 환경)
로컬에 PostgreSQL이 없어 `alembic revision --autogenerate`가 실패했다.
→ `005_add_vault_secret_and_credential_updated_at_to_server_accounts.py`를 수동 작성했다. `op.alter_column`으로 `encrypted_credential`을 nullable=True로 변경하는 downgrade-safe 마이그레이션을 작성했다.

### 문제 2: `encrypted_credential` nullable 불일치
vault 타입 계정은 `encrypted_credential`에 값이 없어야 하는데 모델이 `nullable=False`였다.
→ 모델을 `nullable=True, default=""`로 변경하고 마이그레이션에도 `alter_column` 추가.

---

## 후속 과제 / 기술 부채

| 항목 | 우선순위 |
|------|---------|
| 계정 credential 수동 변경 API(`PATCH /server-accounts/{id}`) 추가 및 `credential_updated_at` 갱신 | 중 |
| 임포트 파일 컬럼 유효성 검증 강화 (포트 범위, IP 형식 등) | 저 |
| vault 계정 생성 시 `vault_secret_id` 존재 여부 DB 사전 검증 | 중 |
| Telnet 프록시 credential 사용 여부 재검토 (현재 미사용) | 저 |
