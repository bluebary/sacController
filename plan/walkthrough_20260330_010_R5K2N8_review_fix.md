# Walkthrough: FD1 리뷰 반영 — 010_R5K2N8 Warning 수정

> JobCode: 010_R5K2N8 (리뷰 수정)
> 실행일: 2026-03-30
> 기반 리뷰: [review_20260330_010_R5K2N8.md](review_20260330_010_R5K2N8.md)

---

## 1. 구현 결과 요약

리뷰 보고서에서 지적된 Warning 3건 및 Suggestion 2건을 모두 수정하였다.

### 수정된 파일 목록

| 파일 | 수정 내용 |
|------|-----------|
| `frontend/src/utils/format.ts` | 신규 생성 — `formatDuration`, `formatTimestamp`, `escapeCsvCell` 공통 유틸 |
| `frontend/src/pages/Logs.tsx` | W1: CSV 셀 `escapeCsvCell()` 적용, W2: utils 임포트 |
| `frontend/src/components/audit/AuditTable.tsx` | W2: 중복 헬퍼 제거 → `utils/format` 임포트 |
| `frontend/src/components/audit/SessionQuickViewDrawer.tsx` | W2: 중복 헬퍼 제거, W3: `enabled: !!entry && open`으로 수정 |
| `frontend/src/components/player/AsciiPlayer.tsx` | S2: 미사용 `onSeek` prop 제거 |
| `frontend/index.html` | S4: Google Fonts → jsDelivr Pretendard 공식 CDN으로 교체 |

---

## 2. 주요 기술 결정 사항

### 2-1. `escapeCsvCell` 구현 전략
수식 인젝션 방어(`=`, `+`, `-`, `@` 시작 값에 `'` 접두사)와 RFC 4180 CSV 이스케이프(쉼표/줄바꿈/따옴표 포함 시 `"` 래핑, 내부 `"` → `""`)를 동시에 적용하였다.

### 2-2. Pretendard CDN 교체
Google Fonts CDN은 Pretendard를 공식 지원하지 않아 404가 발생할 수 있다. Pretendard 공식 jsDelivr CDN(`cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9`)의 Variable 폰트 버전으로 교체하여 안정적인 폰트 로딩을 보장한다. Variable 폰트는 단일 파일로 400~700 weight를 모두 포함하므로 별도 weight 지정이 불필요하다.

### 2-3. `enabled: !!entry && open` 조건
Drawer가 닫혀도 `entry` state가 유지되는 구조(`onClose`에서 `entry` 를 지우지 않음)로 인한 불필요한 API 호출을 방지한다. `SessionPlaybackModal`은 이미 동일 패턴으로 구현되어 있었으므로 일관성이 맞춰졌다.

---

## 3. 발생 이슈 및 해결

### 이슈 1: AuditTable.tsx Edit 도구 문자 인식 실패
파일 내 유니코드 em-dash(`—`) 문자가 포함된 함수를 선택하려 할 때 old_string 불일치 발생. 파일을 직접 Read하여 정확한 문자열로 재시도하여 해결.

---

## 4. 교훈

- **CSV 출력 보안**: 서버 측 데이터라 해도 사용자 이름·IP 등은 외부 입력이 반영될 수 있으므로, CSV Export에서 항상 셀 이스케이프와 수식 인젝션 방어를 적용해야 한다.
- **useQuery `enabled` 조건**: Drawer/Modal 컴포넌트의 `useQuery`는 `enabled` 조건에 반드시 `open` 상태를 포함해야 한다. state에 `entry`가 남은 채 닫힐 경우 불필요한 API 호출이 발생하기 때문이다.
- **Dead prop 조기 제거**: 미사용 prop(`onSeek`)은 향후 확장점으로 남기기보다 실제 필요 시 추가하는 것이 코드 명확성에 유리하다.

---

## 5. 후속 과제 및 기술 부채

| 항목 | 우선순위 | 설명 |
|------|----------|------|
| 백엔드 세션 API 개선 | 높음 | `user_name`, `server_host`, `duration_seconds` 백엔드 반환 구조 개선 |
| 녹화 파일 존재 확인 | 중간 | Play 아이콘 비활성화 조건 추가 |
| 세션 duration 계산 | 중간 | 전용 `/api/audit/sessions/{id}` 엔드포인트 구현 |
| RDP 세션 재생 분기 | 낮음 | GuacPlayer 통합 |
| 프론트엔드 테스트 | 낮음 | audit 컴포넌트 단위/통합 테스트 |
