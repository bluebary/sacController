# SAC Backend Critical 수정 재검증 리뷰

> 리뷰 대상: review_20260330_BACKEND_ALL.md에서 식별된 Critical 8건의 수정 사항
> 리뷰일: 2026-03-30
> 리뷰어: Claude (자동 리뷰)
> 기반 문서: review_20260330_BACKEND_ALL.md

---

## 리뷰 요약

- **전체 평가**: **Clean**
- **한 줄 요약**: Critical 8건 모두 정확하게 수정됨. 수정으로 인한 신규 Critical/Warning 없음. 기존 Warning 15건은 별도 스프린트에서 처리.

---

## 계획 대비 이행 점검

| # | Critical 항목 | 수정 상태 | 검증 결과 |
|---|--------------|-----------|-----------|
| C1 | 비밀번호 로테이션 커맨드 인젝션 | ✅ 수정 | 특수문자 제거 + `input=` 파라미터 사용 |
| C2 | SFTP 경로 탐색 취약점 | ✅ 수정 | `_validate_remote_path()` — ls/upload/download 3곳 적용 |
| C3 | 감사 로그 API 인증 누락 | ✅ 수정 | `require_roles("admin")` — 3 엔드포인트 적용 |
| C4 | 관리자 WebSocket 인증 누락 | ✅ 수정 | `_verify_admin_ws()` — JWT+역할 검증, 2 엔드포인트 적용 |
| C5 | 암호화 키 재생성 결함 | ✅ 수정 | 모듈 레벨 캐싱 + 미설정 시 RuntimeError |
| C6 | TOTP 시크릿 평문 저장 | ✅ 수정 | AES-256-GCM 암호화/복호화, `secrets.randbelow()` 적용 |
| C7 | SSH 키 인증 타입 불일치 | ✅ 수정 | `asyncssh.import_private_key()` 사용 |
| C8 | SSO 민감 정보 평문 저장 | ✅ 수정 | 전체 config JSON 암호화, 평문 fallback으로 하위 호환 |

---

## 코드 품질 지적사항

### Critical — 0건

없음.

### Warning — 0건

없음. (기존 리뷰의 Warning 15건은 별도 트래킹)

### Suggestion — 3건 (수정에 의해 신규 식별)

#### S1. `passwd` 명령의 username 미이스케이프

- **파일**: `src/sac/vault/rotation.py:52`
- **내용**: `f"passwd --stdin {account.username}"` — username이 f-string으로 직접 삽입됨. 관리자가 서버 계정 username을 DB에 저장하므로 공격 벡터는 제한적이나, 방어적으로 `shlex.quote()`를 적용하면 더 안전.
- **심각도**: 낮음 (관리자 전용 데이터)

#### S2. C8 fallback의 광범위한 예외 처리

- **파일**: `src/sac/auth/sso/router.py:33-38`
- **내용**: `_decrypt_provider_config()`에서 `except Exception`이 복호화 실패뿐 아니라 프로그래밍 오류까지 캐치. `except (ValueError, InvalidTag, binascii.Error)` 등 구체적 예외로 좁히면 디버깅에 유리.
- **심각도**: 낮음

#### S3. WebSocket 인증 후 accept 순서

- **파일**: `src/sac/proxy/monitor.py:65-66`
- **내용**: `accept()` 후 `_verify_admin_ws()` 호출. 인증 실패 시 즉시 close되지만, 짧은 시간 비인가 연결이 존재. WebSocket 프로토콜 제약상 불가피하며 실질적 위험은 없음.
- **심각도**: 정보 수준

---

## 긍정적 사항

1. **C1+C7 동시 수정**: `rotation.py`에서 커맨드 인젝션과 SSH 키 타입을 한 번에 해결하고, 스케줄러 로깅도 개선.
2. **C2 일관된 적용**: `_validate_remote_path()`가 ls/upload/download 3곳 모두에 빠짐없이 적용됨.
3. **C5 null-byte 패딩**: `b"0"` 대신 `b"\x00"`으로 교체하여 키 파생의 예측 가능성 감소.
4. **C6 `secrets.randbelow()` 교체**: TOTP 암호화와 함께 이메일 MFA 코드의 비보안 난수(`random`)도 수정.
5. **C8 하위 호환**: 평문 JSON fallback으로 기존 데이터 마이그레이션 없이도 동작 보장.

---

## 후속 조치 권고

### 즉시 수정 필요 (Critical)

없음.

### 다음 스프린트 반영 권고

- 기존 리뷰(review_20260330_BACKEND_ALL.md)의 Warning 15건 처리
- 기존 TOTP 시크릿이 평문으로 저장된 데이터에 대한 일회성 마이그레이션 스크립트 작성
- 기존 SSO 프로바이더 설정에 대한 일회성 암호화 마이그레이션

### 장기 개선 사항

- S1~S3 항목 순차 반영
