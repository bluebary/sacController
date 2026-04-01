# SAC 테스트 계획서

> 작성일: 2026-03-28
> 최종 점검일: 2026-03-29
> 기반 문서: plan/plan-backend.md, plan/plan-frontend.md, plan/plan.md
> 대상 범위: Phase B1-1 ~ B3, Phase F1 ~ F3 전체 구현 완료 코드
> 상태: **미착수** — 전체 구현 완료 후 테스트 인프라 구축부터 시작 예정

---

## 전체 진행 현황

| Phase | 설명 | 대상 | 상태 |
|-------|------|------|------|
| T1 | 테스트 인프라 구축 + 기존 Gap 보완 | Backend | ✅ 완료 (2026-03-30) |
| T2 | API 엔드포인트 통합 테스트 (B1 범위) | Backend | ✅ 완료 (2026-03-30) |
| T3 | Phase B2 기능 테스트 | Backend | ✅ 완료 (2026-03-30) |
| T4 | Phase B3 기능 테스트 | Backend | ✅ 완료 (2026-03-30) |
| T5 | 보안 테스트 | Backend | ✅ 완료 (2026-03-30) |
| TF1 | Frontend 테스트 인프라 + 단위 테스트 | Frontend | ✅ 완료 (2026-03-31) |
| TF1-remaining | 잔여 컴포넌트 단위 테스트 | Frontend | ✅ 완료 (2026-03-31) |
| TF2 infra | Playwright E2E 인프라 + 기본 16개 | Frontend | ✅ 완료 (2026-03-31) |
| **TF3** | **Playwright E2E 전체 통합 테스트 (112개)** | **Frontend** | **✅ 완료 (2026-04-01)** |

---

## 상세 계획

| 문서 | 범위 |
|------|------|
| [plan-test-backend.md](plan-test-backend.md) | Backend 테스트 (T1~T5): Oracle Cloud VM 환경, SSH 터널, 단위/통합/API/보안 테스트, CI |
| [plan-test-frontend.md](plan-test-frontend.md) | Frontend 테스트 (TF1~TF2): Vitest + RTL 단위, Playwright E2E |

---

## 현재 테스트 현황 분석

### 기존 테스트 요약

| 모듈 | 파일 수 | 테스트 수 | 상태 |
|------|---------|----------|------|
| test_auth | 4 | ~24 | 단위 테스트 완료 (mock 기반) |
| test_rbac | 1 | 7 | 단위 테스트 완료 (mock 기반) |
| test_assets | 1 | 2 | 최소 수준 |
| test_policy | 1 | 8 | 단위 테스트 완료 (mock 기반) |
| test_audit | 3 | 8 | 단위 테스트 + 마이그레이션 검증 |
| test_proxy | 2 | 7 | Guacamole 프로토콜만, SSH는 placeholder |
| test_e2e | 2 | 7 | mock 기반 시뮬레이션 |
| **합계** | **14** | **~63** | |
| frontend | 0 | 0 | 전무 |

### 핵심 Gap

1. **통합 테스트 부재** — 모든 테스트가 mock 기반, 실제 DB/Redis 연동 테스트 없음
2. **API 엔드포인트 테스트 부재** — Router 레벨 HTTP 테스트 전무
3. **WebSocket 프록시 테스트 부재** — SSH/Telnet/RDP 프록시 실제 동작 미검증
4. **Phase B2/B3 신규 모듈 미테스트** — vault, workflow, alert, siem, sftp, recording, monitor, sso, command_filter, escalation
5. **Frontend 테스트 전무** — 단위/통합/E2E 모두 없음

---

## 실행 순서 및 의존 관계

```
[Backend]                              [Frontend]

Phase T1 (인프라 + 보강)
  │
  ▼
Phase T2 (API 통합 — B1 범위) ──▶ Phase T5 (보안, 병렬 가능)
  │
  ▼                                     Phase TF1 (단위 테스트)
Phase T3 (B2 기능 테스트)                 │
  │                                      ▼
  ▼                                     Phase TF2 (통합/E2E)
Phase T4 (B3 기능 테스트)
```

> Backend T1은 Frontend TF1과 병렬 착수 가능. TF2는 Backend API가 안정된 후(T2+) 착수 권장.
