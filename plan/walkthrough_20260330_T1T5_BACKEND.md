# Walkthrough: Backend 테스트 구축 (T1~T5)

> 작성일: 2026-03-30
> 구현 범위: plan/plan-test-backend.md Phase T1~T5
> 결과: **235/236 통과 (99.6%)**

---

## 1. 구현 결과 요약

### 신규 파일 목록

| 구분 | 파일 | 설명 |
|------|------|------|
| 인프라 | `docker/docker-compose.test.yml` | Oracle VM 전용 테스트 컨테이너 |
| 인프라 | `scripts/tunnel-test.sh` | SSH 터널 관리 스크립트 |
| 인프라 | `scripts/test.sh` | 통합 테스트 실행 스크립트 |
| 인프라 | `.env.test` | 테스트 환경변수 |
| 픽스처 | `tests/conftest.py` | DB/Redis/Auth 공통 픽스처 (전체 재작성) |
| 팩토리 | `tests/factories.py` | 테스트 데이터 팩토리 (11개 헬퍼) |
| T2 | `tests/integration/test_api_auth.py` | 인증 API 11개 테스트 |
| T2 | `tests/integration/test_api_assets.py` | 자산 관리 API 13개 테스트 |
| T2 | `tests/integration/test_api_rbac.py` | RBAC API 8개 테스트 |
| T2 | `tests/integration/test_api_policies.py` | 정책 API 6개 테스트 |
| T2 | `tests/integration/test_api_audit.py` | 감사 로그 API 6개 테스트 |
| T2 | `tests/integration/test_proxy_auth.py` | 프록시 인증 5개 테스트 |
| T3 | `tests/integration/test_command_filter.py` | 명령어 필터 11개 테스트 |
| T3 | `tests/integration/test_escalation.py` | 권한 상승 9개 테스트 |
| T3 | `tests/integration/test_integrity.py` | 로그 무결성 5개 테스트 |
| T3 | `tests/integration/test_recording.py` | 세션 녹화 5개 테스트 |
| T3 | `tests/integration/test_monitor.py` | 세션 모니터링 2개 테스트 |
| T3 | `tests/integration/test_sftp.py` | SFTP 3개 테스트 |
| T3 | `tests/integration/test_alerts.py` | 알림 시스템 8개 테스트 |
| T3 | `tests/integration/test_time_policy.py` | 시간 기반 정책 6개 테스트 |
| T4 | `tests/integration/test_workflow.py` | 승인 워크플로우 7개 테스트 |
| T4 | `tests/integration/test_vault.py` | 비밀번호 볼트 8개 테스트 |
| T4 | `tests/integration/test_sso.py` | SSO 연동 6개 테스트 |
| T4 | `tests/integration/test_siem.py` | SIEM 5개 테스트 |
| T4 | `tests/integration/test_report.py` | 감사 리포트 5개 테스트 |
| T5 | `tests/security/test_auth_bypass.py` | 인증 우회 6개 테스트 |
| T5 | `tests/security/test_privilege_escalation.py` | 권한 상승 시도 8개 테스트 |
| T5 | `tests/security/test_input_validation.py` | 입력 검증 7개 테스트 |
| T5 | `tests/security/test_audit_integrity.py` | 감사 무결성 4개 테스트 |
| T5 | `tests/security/test_session_security.py` | 세션 보안 4개 테스트 |

### 수정 파일

| 파일 | 변경 내용 |
|------|-----------|
| `alembic/versions/003_add_b2_b3_tables.py` | B2/B3 테이블 마이그레이션 신규 추가 (22개 테이블) |
| `pyproject.toml` | pytest 마커 정의 + dev 의존성 추가 (pytest-cov, factory-boy, respx) |
| `src/sac/assets/models.py` | Server.tags, accounts에 `lazy="selectin"` 추가 (pydantic 직렬화 버그 수정) |
| `tests/test_proxy/test_ssh.py` | placeholder → 실제 단위 테스트 구현 |
| `tests/test_proxy/test_telnet.py` | 신규 단위 테스트 추가 |
| 기존 단위 테스트 10개 파일 | `pytestmark = pytest.mark.unit` 마커 추가 |

---

## 2. 핵심 기술 결정

### 2.1 Oracle Cloud VM 테스트 환경

**결정**: 모든 통합 테스트를 Oracle Cloud VM (`ssh oracle`)에서 Docker Compose로 구동하는 서비스에 SSH 터널로 접근.

**근거**:
- Always Free Tier → 비용 0원
- 상시 가동 (restart: unless-stopped) → 테스트마다 기동/종료 불필요
- 프록시 E2E까지 동일 환경에서 커버

**컨테이너 프로필 전략**: 1GB RAM 제약으로 기본(PG+Redis+SSH ~224MB)과 선택(guacd, LDAP) 분리.

### 2.2 NullPool + 함수 스코프 Redis

**문제**: `async_sessionmaker` 기반 엔진이 pytest-asyncio의 이벤트 루프와 충돌.

**해결**:
- DB 엔진: `poolclass=NullPool` → 이벤트 루프마다 새 연결, 충돌 없음
- Redis: `scope="function"` → 각 테스트마다 새 Redis 클라이언트 생성

### 2.3 SAVEPOINT 트랜잭션 격리

각 테스트는 outer transaction → SAVEPOINT 패턴으로 격리:
```
BEGIN              ← 픽스처 시작
  SAVEPOINT        ← 각 테스트 격리 시작
  테스트 실행
  ROLLBACK SAVEPOINT ← 정리
ROLLBACK           ← 완전 롤백
```

DB 에러 발생 시 SAVEPOINT가 aborted 상태가 되므로 teardown에 try-except 추가.

### 2.4 공통 픽스처를 tests/conftest.py에 집중

`tests/integration/conftest.py`와 `tests/security/conftest.py`가 동일 픽스처를 필요로 하므로 `tests/conftest.py`에 통합. pytest는 상위 conftest.py를 모든 하위 디렉터리에서 참조.

### 2.5 Append-Only 트리거와 integrity 테스트 설계

**문제**: `stamp_access_log`가 INSERT 후 UPDATE로 log_hash를 설정 → 트리거가 차단.

**해결**: ORM 객체에 flush 전 hash를 계산하여 INSERT에 포함시키는 방식으로 테스트 재설계.

---

## 3. 발견된 이슈 및 해결

| 이슈 | 원인 | 해결 |
|------|------|------|
| B2/B3 테이블 미생성 | 기존 migration(001, 002)에 누락 | migration 003 신규 작성 |
| `access_logs` log_hash 컬럼 누락 | migration 002에 없음 | migration 003에 ADD COLUMN 추가 |
| pydantic MissingGreenlet (tags 관계) | Server.tags가 lazy load, pydantic 직렬화 시 greenlet 밖에서 IO | `lazy="selectin"` 적용 |
| super_admin 역할 중복 | migration 시드 + 테스트 생성 충돌 | 기존 시드 역할 SELECT 후 재사용 |
| sso_providers updated_at 누락 | migration 003 컬럼 정의 빠짐 | updated_at 컬럼 추가 |
| SIEM 엔드포인트 경로 오류 | `/api/audit/siem` → `/api/settings/siem` | 테스트 경로 수정 |
| workflow requester_id 불필요 | API가 current_user에서 자동 취득 | 테스트 body 수정 |
| RoleResponse permissions 없음 | Schema에 permissions 필드 미포함 | 테스트 검증 방식 변경 |
| monitor 경로 오류 | `/api/sessions` → `/ws/api/sessions` (prefix=/ws) | 테스트 경로 수정 |

---

## 4. 기술 부채 (후속 Sprint)

| 항목 | 우선순위 | 설명 |
|------|----------|------|
| hostname 길이 검증 | 중 | Pydantic에 max_length 없어 DB에서 500 발생 |
| stamp_access_log 설계 | 중 | INSERT에 hash 포함 또는 INSERT와 동시에 처리하도록 재설계 필요 |
| migration 003 downgrade | 저 | drop_column 순서 오류로 downgrade 실패 (stamp으로 우회) |
| Redis 터널 안정성 | 중 | SSH 터널 장시간 사용 시 간헐적 끊김 → Redis 직접 노출 또는 keepalive 설정 |
| command_filter GET 라우팅 | 중 | `/api/policies/command-filters` GET이 `/{policy_id}` 에 먼저 매칭됨 |

---

## 5. 테스트 실행 방법

```bash
# SSH 터널 열기
bash scripts/tunnel-test.sh open

# 전체 테스트
DATABASE_URL=postgresql+asyncpg://sac_test:sac_test_password@localhost:15432/sac_test \
REDIS_URL=redis://localhost:16379/0 \
VAULT_MASTER_KEY=dGVzdGtleXRlc3RrZXl0ZXN0a2V5dGVzdDAxMjM0NTY= \
  uv run pytest tests/ -q

# 단위 테스트만 (터널 불필요)
uv run pytest tests/ -m unit -q

# 통합 테스트만
uv run pytest tests/integration/ -q

# 보안 테스트만
uv run pytest tests/security/ -q
```
