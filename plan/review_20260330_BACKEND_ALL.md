# SAC Backend 전체 Phase (B1-1 ~ B3) 통합 코드 리뷰

> 리뷰 대상: Phase B1-1, B1-2, B1-3, B2, B3 (Backend 전체)
> 리뷰일: 2026-03-30
> 리뷰어: Claude (자동 리뷰)
> 기반 문서: plan-backend.md, 각 Phase별 implement_plan 및 walkthrough

---

## 리뷰 요약

- **전체 평가**: ~~Critical~~ → **Warning** (2026-03-30 Critical 8건 수정 완료)
- **한 줄 요약**: Critical 이슈 8건 모두 수정됨. Warning/Suggestion 항목은 다음 스프린트에서 처리 권고.

### Critical 수정 이력 (2026-03-30)

| # | 이슈 | 수정 파일 | 상태 |
|---|------|-----------|------|
| C1 | 비밀번호 로테이션 커맨드 인젝션 | `vault/rotation.py` | ✅ 수정 |
| C2 | SFTP 경로 탐색 취약점 | `proxy/sftp.py` | ✅ 수정 |
| C3 | 감사 로그 API 인증 누락 | `audit/router.py` | ✅ 수정 |
| C4 | 관리자 WebSocket 인증 누락 | `proxy/monitor.py` | ✅ 수정 |
| C5 | 암호화 키 재생성 결함 | `assets/service.py` | ✅ 수정 |
| C6 | TOTP 시크릿 평문 저장 | `auth/mfa.py`, `auth/router.py` | ✅ 수정 |
| C7 | SSH 키 인증 타입 불일치 | `vault/rotation.py` | ✅ 수정 |
| C8 | SSO 민감 정보 평문 저장 | `auth/sso/router.py` | ✅ 수정 |

---

## 계획 대비 이행 점검

### Phase B1-1: 인프라 + 프록시 POC

| 항목 | 상태 | 비고 |
|------|------|------|
| 프로젝트 구조 스캐폴딩 | ✅ 완료 | FastAPI 앱 팩토리, Pydantic Settings |
| Docker Compose 구성 | ✅ 완료 | PostgreSQL, Redis, guacd, SAC 컨테이너 |
| DB 연결 + Alembic | ✅ 완료 | async SQLAlchemy 2.0 + asyncpg |
| Redis 연결 | ✅ 완료 | 연결 풀 + 헬스체크 |
| WebSocket SSH 프록시 | ✅ 완료 | asyncssh 기반, 양방향 스트림 |
| WebSocket Telnet 프록시 | ✅ 완료 | asyncio 기반 |
| WebSocket RDP 프록시 | ✅ 완료 | Guacamole 프로토콜 자체 구현 |
| 테스트 인프라 | ⬜ 미완 | walkthrough에 기술 부채로 기록됨 |

### Phase B1-2: 인증 + 자산 + RBAC

| 항목 | 상태 | 비고 |
|------|------|------|
| 사용자 인증 (로그인/회원가입/JWT) | ✅ 완료 | RS256, Access+Refresh Token |
| 비밀번호 정책 엔진 | ✅ 완료 | 복잡도, 재사용 금지, 계정 잠금 |
| MFA - TOTP | ✅ 완료 | **단, TOTP secret 평문 저장 (계획은 AES-256-GCM 암호화)** |
| MFA - 이메일 | ✅ 완료 | **`random` 모듈 사용 (비보안 난수)** |
| 서버 CRUD | ✅ 완료 | |
| 서버 그룹/태그 | ✅ 완료 | |
| 계정 관리 | ✅ 완료 | |
| SSH 키 관리 | ⬜ 미완 | 후속 Sprint |
| RBAC 접근제어 | ✅ 완료 | Role/Permission 다대다, 와일드카드 지원 |
| 접근 정책 엔진 | ✅ 완료 | deny-first, IP 기반 |
| 프록시 통합 | ✅ 완료 | WebSocket 핸드셰이크 시 JWT+RBAC+정책 검증 |

### Phase B1-3: 감사 로깅 + 통합

| 항목 | 상태 | 비고 |
|------|------|------|
| AccessLog / CommandLog 모델 | ✅ 완료 | |
| Append-Only (PostgreSQL Trigger) | ✅ 완료 | UPDATE/DELETE 차단 테스트 통과 |
| 인증 시도 자동 기록 미들웨어 | ✅ 완료 | **WebSocket 인증 거부는 미기록** |
| 명령어 캡처 | ✅ 완료 | SSH/Telnet Enter 키 기반 버퍼링 |
| 유휴 세션 타임아웃 | ⚠️ 부분 | **코드 존재하나 프록시에 통합 안 됨** |
| HTTPS 터널링 (Nginx) | ✅ 완료 | TLS 1.2+, WebSocket 프록시 |
| 로그 조회 API | ✅ 완료 | **인증 검증 누락** |
| 통합 테스트 | ⬜ 미완 | 후속 Sprint |

### Phase B2: 핵심 강화

| 항목 | 상태 | 비고 |
|------|------|------|
| 세션 녹화 (SSH/Telnet asciicast) | ✅ 완료 | |
| 세션 녹화 (RDP guacd) | ✅ 완료 | |
| 녹화 정책 / 자동 삭제 | ✅ 완료 | |
| 세션 재생 API | ✅ 완료 | |
| 명령어 필터링 (블랙리스트) | ✅ 완료 | |
| 명령어 필터링 (화이트리스트) | ⬜ 미완 | 코드에 whitelist 분기 없음 |
| 임시 권한 상승 | ✅ 완료 | **Race condition 존재** |
| 실시간 세션 모니터링 | ✅ 완료 | **WebSocket 인증 누락** |
| 강제 종료 | ✅ 완료 | Redis Pub/Sub 기반 |
| 시간 기반 접근제어 | ✅ 완료 | **UTC 고정, 타임존 미지원** |
| 파일 전송 (SFTP) | ✅ 완료 | **경로 탐색 취약점** |
| 로그 무결성 (체인 해싱) | ⚠️ 부분 | **함수 존재하나 호출되지 않음** |
| 실시간 알림 | ✅ 완료 | 이메일 + Webhook |

### Phase B3: 엔터프라이즈

| 항목 | 상태 | 비고 |
|------|------|------|
| SSO - LDAP | ✅ 완료 | **필터 인젝션 위험, TLS 검증 없음** |
| SSO - SAML | ✅ 완료 | **SLO 미완, 개인키 평문 저장** |
| SSO - OIDC | ✅ 완료 | **state 검증 누락** |
| 승인 워크플로우 | ✅ 완료 | **Race condition, 승인자 권한 미검증** |
| 비밀번호 볼트 (AES-256-GCM) | ✅ 완료 | 암호화/복호화 정확 |
| 마스터 키 로테이션 | ✅ 완료 | **원자성 없음, 부분 실패 시 복구 불가** |
| 비밀번호 자동 로테이션 | ✅ 완료 | **커맨드 인젝션 취약점** |
| SIEM (ElasticSearch) | ✅ 완료 | **PII 마스킹 없음** |
| 감사 리포트 | ✅ 완료 | **인메모리 저장, 재시작 시 유실** |
| CLI (sac-cli) | ✅ 완료 | |

### 계획 외 항목

| 항목 | Phase | 비고 |
|------|-------|------|
| B1-1에서 B1-2+ 기능 포함 | B1-1 | 프록시 코드에 인증/RBAC/감사 로직이 이미 통합됨 (scope creep이나 실질적 문제 아님) |

---

## 코드 품질 지적사항

### Critical (즉시 수정 필요) — 8건

#### C1. 비밀번호 로테이션 커맨드 인젝션

- **파일**: `src/sac/vault/rotation.py:45,48`
- **문제**: `echo '{new_password}' | passwd --stdin {username}` 형태로 쉘 명령어 구성. 생성된 비밀번호에 `$`, `` ` ``, `'` 등 쉘 메타문자가 포함될 경우 임의 명령어 실행 가능.
- **영향**: 대상 서버에서 원격 코드 실행 (RCE)
- **수정 방안**:
  ```python
  # 방법 1: 비밀번호 생성 시 특수문자 제외
  charset = string.ascii_letters + string.digits
  # 방법 2: stdin으로 직접 전달 (쉘 해석 회피)
  result = await conn.run("passwd --stdin " + shlex.quote(account.username),
                          input=new_password, check=False)
  ```

#### C2. SFTP 경로 탐색(Path Traversal) 취약점

- **파일**: `src/sac/proxy/sftp.py:83,117,148`
- **문제**: 사용자 입력 `path` 파라미터를 검증 없이 SFTP 명령에 직접 전달. `../../etc/passwd` 등으로 임의 파일 접근 가능.
- **영향**: 대상 서버의 파일 시스템 전체 접근
- **수정 방안**:
  ```python
  from pathlib import PurePosixPath
  def validate_path(path: str, base: str = "/home") -> str:
      resolved = PurePosixPath(path)
      try:
          resolved.relative_to(base)
      except ValueError:
          raise HTTPException(400, "Path traversal not allowed")
      return str(resolved)
  ```

#### C3. 감사 로그 API 인증 누락

- **파일**: `src/sac/audit/router.py:21-127`
- **문제**: `/api/audit/access-logs`, `/api/audit/command-logs`, `/api/audit/sessions` 엔드포인트에 인증/인가 검증 없음. 모든 사용자가 전체 감사 로그 열람 가능.
- **영향**: 민감한 접근 기록 및 명령어 로그 유출
- **수정 방안**: 모든 GET 엔드포인트에 `Depends(require_roles("admin"))` 추가.

#### C4. 관리자 WebSocket 엔드포인트 인증 누락

- **파일**: `src/sac/proxy/monitor.py:30,57`
- **문제**: `/admin/sessions` (활성 세션 목록), `/admin/mirror/{session_id}` (세션 미러링) WebSocket에 인증 검증 없음.
- **영향**: 비인가 사용자가 모든 활성 세션 모니터링 및 터미널 출력 관찰 가능
- **수정 방안**: WebSocket accept 전 JWT 토큰 검증 + admin 역할 확인 로직 추가.

#### C5. 암호화 키 관리 결함 (Fernet 키 재생성)

- **파일**: `src/sac/assets/service.py:21-26`
- **문제**: `ENCRYPTION_KEY` 미설정 시 호출마다 새 Fernet 키 생성. 서버 재시작 또는 멀티 워커 환경에서 기존 암호화 데이터 복호화 불가.
- **영향**: 서버 계정 자격 증명 영구 손실
- **수정 방안**:
  ```python
  if not key:
      raise ValueError("ENCRYPTION_KEY must be set")
  ```
  키 캐싱(모듈 글로벌) 추가.

#### C6. TOTP 시크릿 평문 DB 저장

- **파일**: `src/sac/auth/models.py:32`
- **문제**: 계획서에 AES-256-GCM 암호화 명시되었으나, TOTP 시크릿이 평문으로 DB에 저장됨.
- **영향**: DB 유출 시 모든 사용자의 MFA 우회 가능
- **수정 방안**: `src/sac/vault/service.py`의 `encrypt_secret()`/`decrypt_secret()`을 활용하여 암호화 저장.

#### C7. 비밀번호 로테이션 SSH 키 인증 타입 불일치

- **파일**: `src/sac/vault/rotation.py:42`
- **문제**: `connect_kwargs["client_keys"] = [old_credential]`에서 asyncssh는 파일 경로를 기대하나, 복호화된 키 문자열을 직접 전달.
- **영향**: SSH 키 기반 계정의 비밀번호 로테이션 실패
- **수정 방안**: 임시 파일에 키 내용 저장 후 경로 전달, 또는 `asyncssh.import_private_key()` 사용.

#### C8. SSO 프로바이더 설정 내 민감 정보 평문 저장

- **파일**: `src/sac/auth/sso/router.py:69,93`, `src/sac/auth/sso/saml.py:39-40`
- **문제**: LDAP bind 비밀번호, SAML SP 개인키, OIDC client secret이 JSON 평문으로 DB 저장.
- **영향**: DB 유출 시 모든 SSO 프로바이더 자격 증명 노출
- **수정 방안**: `vault/service.py`의 암호화 함수를 활용하여 민감 필드 암호화 저장.

---

### Warning (다음 스프린트 반영 권고) — 15건

#### W1. 유휴 세션 타임아웃 미통합

- **파일**: `src/sac/proxy/session.py:93-119`
- **문제**: `idle_timeout_monitor()` 함수 존재하나 SSH/Telnet/RDP 핸들러에서 호출되지 않음. 세션이 무기한 유지됨.

#### W2. 해시 체인 무결성 함수 미호출

- **파일**: `src/sac/audit/integrity.py:29-48`, `src/sac/audit/service.py`
- **문제**: `stamp_access_log()`, `stamp_command_log()` 함수가 존재하나 서비스에서 호출되지 않아 `log_hash`가 항상 NULL.

#### W3. 명령어 필터 화이트리스트 모드 미구현

- **파일**: `src/sac/policy/command_filter.py:44-49`
- **문제**: `filter_type == "blacklist"`만 처리. 화이트리스트 모드 생성 시 모든 명령어가 허용됨 (사일런트 실패).

#### W4. 승인 워크플로우 Race Condition

- **파일**: `src/sac/workflow/service.py:56-70`
- **문제**: 동시 승인 요청 시 `status == "pending"` 검사와 업데이트 사이에 경합 조건. `select(...).with_for_update()` 필요.

#### W5. 승인자 권한 미검증

- **파일**: `src/sac/workflow/service.py:49-71`
- **문제**: 모든 admin이 모든 요청을 승인 가능. 리소스별 승인 권한 분리 없음.

#### W6. 볼트 마스터 키 로테이션 원자성 부재

- **파일**: `src/sac/vault/router.py:132-149`
- **문제**: 다수 시크릿 재암호화 중 실패 시 일부만 새 키로 암호화된 불일치 상태 발생 가능.

#### W7. JWT 키 재생성 문제

- **파일**: `src/sac/auth/jwt.py:19-42`
- **문제**: `JWT_PRIVATE_KEY` 미설정 시 시작마다 새 RSA 키 생성. 멀티 워커에서 토큰 검증 실패.

#### W8. 이메일 MFA 코드 비보안 난수

- **파일**: `src/sac/auth/mfa.py:49-50`
- **문제**: `random.randint()` 사용. `secrets` 모듈 사용 필요.

#### W9. SSH Host Key 검증 비활성화

- **파일**: `src/sac/proxy/ssh.py:118`
- **문제**: `known_hosts=None`으로 MITM 공격에 노출. TOFU 또는 known_hosts 검증 구현 필요.

#### W10. LDAP 필터 인젝션 위험

- **파일**: `src/sac/auth/sso/ldap.py:22-24,35-36`
- **문제**: 관리자 설정 `user_filter`에 LDAP 연산자(`|`, `&`) 삽입 가능. 필터 템플릿 검증 필요.

#### W11. OIDC State 검증 누락

- **파일**: `src/sac/auth/sso/oidc.py:33`, `router.py:168-190`
- **문제**: OIDC 콜백에서 `state` 파라미터 검증 없음. CSRF 공격 가능.

#### W12. 시간 기반 정책 타임존 미지원

- **파일**: `src/sac/policy/engine.py:79`
- **문제**: `datetime.utcnow()` (deprecated) 사용, UTC 고정. 서버/사용자 타임존 반영 불가.

#### W13. SIEM 데이터 PII 마스킹 없음

- **파일**: `src/sac/audit/siem.py:59-72,99-106`
- **문제**: `detail`, `command` 필드가 필터링 없이 ElasticSearch로 전송. 비밀번호, 파일 경로 등 민감 정보 포함 가능.

#### W14. WebSocket 인증 거부 감사 로그 미기록

- **파일**: `src/sac/proxy/ssh.py:106-111`, `telnet.py:124-129`, `rdp.py:66-70`
- **문제**: 프록시 WebSocket 인증 실패 시 감사 로그에 기록되지 않음.

#### W15. 비밀번호 로테이션 스케줄러 예외 무시

- **파일**: `src/sac/vault/rotation.py:85-88`
- **문제**: `except Exception: pass`로 모든 오류 무시. 로테이션 실패가 감지되지 않음.

---

### Suggestion (장기 개선 사항) — 10건

| # | 항목 | 파일 | 비고 |
|---|------|------|------|
| S1 | 명령어 버퍼 크기 제한 없음 | ssh.py:37, telnet.py:39 | 대용량 입력 시 메모리 소진 가능 |
| S2 | Guacamole 1바이트씩 읽기 성능 | guacamole.py | 버퍼링 최적화 필요 |
| S3 | 감사 리포트 인메모리 저장 | report.py:160 | DB 테이블로 전환 |
| S4 | `datetime.utcnow()` deprecated | 전체 | `datetime.now(timezone.utc)` 교체 |
| S5 | 비밀번호 이력 정리 미구현 | auth/models.py | password_history 무한 증가 |
| S6 | 녹화 파일 경로 탐색 (admin 전용) | audit/router.py:170 | `Path.resolve()` + base 검증 |
| S7 | 명령어 필터 정규식 DoS | command_filter.py:46 | 타임아웃 또는 복잡도 제한 |
| S8 | SIEM shipped 플래그 재전송 불가 | siem.py | 재전송 또는 아카이빙 전략 필요 |
| S9 | CLI API 토큰 환경변수 노출 | cli.py:16-20 | 설정 파일 또는 device flow 전환 |
| S10 | ApprovalRequest status 문자열 | workflow/models.py:20 | Enum 타입으로 전환 |

---

## 긍정적 사항

1. **비동기 아키텍처**: 전체 코드가 async/await 패턴으로 일관되게 구현. asyncssh, asyncpg, redis-py async 등 네이티브 비동기 라이브러리 활용.
2. **Guacamole 프로토콜 자체 구현**: Java guacamole-client 없이 Python으로 프로토콜 핸들러를 구현한 것은 기술적으로 의미 있는 성과.
3. **AES-256-GCM 볼트 암호화**: 볼트 서비스의 암호화/복호화 구현이 정확함 (96비트 랜덤 논스, AEAD, nonce+ciphertext 결합).
4. **Append-Only 감사 로그**: PostgreSQL 트리거로 UPDATE/DELETE 차단하는 방식이 적절하며, 테스트로 검증됨.
5. **RBAC 와일드카드 권한**: `*` 리소스/액션 지원으로 유연한 권한 모델 구현.
6. **deny-first 정책 엔진**: IP 범위, 시간대, 서버 그룹 조건 조합이 정확히 구현됨.
7. **타입 안전성**: mypy strict 모드 통과, 전반적으로 타입 힌트가 충실함.
8. **SQLAlchemy ORM 사용**: SQL 인젝션 취약점 없음. 모든 쿼리가 파라미터화됨.
9. **세션 녹화 이중 전략**: SSH/Telnet은 asciicast v2, RDP는 guacd 네이티브 녹화로 프로토콜 특성에 맞는 구현.
10. **FastAPI 의존성 주입 활용**: `require_roles()`, `require_permission()` 팩토리 패턴으로 깔끔한 인가 처리.

---

## 후속 조치 권고

### 즉시 수정 필요 (Critical) — 프로덕션 배포 차단

| 우선순위 | 이슈 | 예상 작업량 |
|----------|------|-------------|
| 1 | C1. 비밀번호 로테이션 커맨드 인젝션 | 소 |
| 2 | C2. SFTP 경로 탐색 취약점 | 소 |
| 3 | C3. 감사 로그 API 인증 누락 | 소 |
| 4 | C4. 관리자 WebSocket 인증 누락 | 소 |
| 5 | C5. 암호화 키 관리 결함 | 소 |
| 6 | C6. TOTP 시크릿 평문 저장 | 중 |
| 7 | C7. SSH 키 인증 타입 불일치 | 소 |
| 8 | C8. SSO 민감 정보 평문 저장 | 중 |

### 다음 스프린트 반영 권고 (Warning)

| 우선순위 | 이슈 |
|----------|------|
| 높음 | W1 유휴 타임아웃 통합, W2 해시 체인 호출, W7 JWT 키 지속성 |
| 중간 | W3 화이트리스트, W4 워크플로우 Race, W5 승인자 권한, W6 키 로테이션 원자성 |
| 중간 | W8 MFA 보안 난수, W9 SSH MITM, W10 LDAP 인젝션, W11 OIDC State |
| 낮음 | W12 타임존, W13 SIEM 마스킹, W14 WS 감사, W15 스케줄러 오류 |

### 장기 개선 사항 (Suggestion)

S1~S10 항목은 기능에는 영향이 적으나 장기 운영 안정성과 보안 강화를 위해 순차적으로 개선 권고.

---

## Phase별 평가 요약

| Phase | 기능 완성도 | 보안 수준 | 코드 품질 | 종합 |
|-------|-------------|-----------|-----------|------|
| B1-1 | 90% (테스트 미완) | Warning | Good | Warning |
| B1-2 | 95% (SSH 키 미완) | Critical (C5, C6) | Good | Critical |
| B1-3 | 85% (타임아웃/해시) | Critical (C3) | Good | Critical |
| B2 | 90% (화이트리스트) | Critical (C2, C4) | Good | Critical |
| B3 | 95% | Critical (C1, C7, C8) | Good | Critical |

> **결론**: Critical 이슈 8건이 해결되기 전까지 Phase를 review-complete로 마킹하지 않습니다.
> Critical 항목 수정 후 재리뷰를 진행하시기 바랍니다.
