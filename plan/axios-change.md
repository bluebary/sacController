# Axios 제거 및 대체 계획

> 작성일: 2026-04-08
> 대상: `frontend/` (axios ^1.13.6)
> 사유: **axios 패키지 supply chain attack 확인** → 즉시 제거 필요
> 영향 범위: Frontend 전용 (Backend는 영향 없음 — Python `httpx` 사용 중)

---

## 1. 현황 조사

### 1.1 axios import 위치 (직접 참조)

| 파일 | 라인 | 용도 |
|------|------|------|
| `frontend/src/api/client.ts` | 1 | `axios.create()`, 인터셉터, 리프레시용 `axios.post` |
| `frontend/src/api/client.test.ts` | 2 | `vi.spyOn(axios, 'post')` 로 리프레시 mock |

> **즉, 직접 import는 단 2곳.** 나머지는 모두 `client.ts`의 default export를 사용.

### 1.2 `client` 사용 분포

`grep -rE "client\.(get|post|put|delete|patch|defaults)"` 결과 **85건**, 약 25개 API 모듈 (`api/*.ts`) 에 분산.

대표 사용 패턴:

```ts
client.get<T>('/api/...', { params })
client.post<T>('/api/...', data)
client.patch<T>('/api/...', data)
client.delete('/api/...')
client.defaults.baseURL                    // sftp.ts:34 (1건)
```

응답 사용은 모두 `res.data` 형태 (= axios 응답 객체 컨벤션 의존).

### 1.3 axios 고급 기능 사용 여부

| 기능 | 사용처 | 비고 |
|------|--------|------|
| 요청 인터셉터 | `client.ts` | Authorization 헤더 주입 |
| 응답 인터셉터 (401 refresh) | `client.ts` | 큐잉 + 재시도 로직 |
| `params` (쿼리스트링) | 다수 | URLSearchParams 로 대체 가능 |
| `headers` 옵션 | 다수 | fetch 헤더로 동일 매핑 |
| `FormData` 업로드 | `sftp.ts:22` | fetch 네이티브 지원 |
| **`onUploadProgress`** | `sftp.ts:27` | ⚠️ **fetch 미지원** — XHR 폴백 필요 |
| `responseType` | 없음 | — |
| `withCredentials` | 없음 | — |
| `cancelToken` / `AbortController` | 없음 | — |
| `client.defaults.baseURL` 읽기 | `sftp.ts:34` | 신규 wrapper에 보존 필요 |

### 1.4 영향이 없는 영역

- **Backend (FastAPI)**: Python httpx 사용 중. axios와 무관.
- **Playwright E2E (`tests/e2e`)**: `page.route()` 기반 mock — axios 의존 없음.
- **MSW handlers (`src/test/handlers.ts`)**: HTTP 레벨 인터셉트 — fetch/XHR 모두 동작.

---

## 2. 대체 옵션 비교

| 옵션 | 번들 크기 | 의존성 | 인터셉터 | 업로드 진행률 | 마이그레이션 비용 |
|------|----------|--------|---------|--------------|----------------|
| **A. 네이티브 fetch + 자작 wrapper** | 0 (코드 ~150줄) | 없음 | 직접 구현 | XHR 폴백 직접 구현 | 낮음 (callsite 무변경) |
| B. `ky` (^1.x) | ~13 KB | 1개 | hooks | ❌ | 중 (응답 구조가 다름 — `.data` 없음) |
| C. `redaxios` | ~1 KB | 없음 (피어 없음) | 부분 지원 | ❌ | 낮음 (axios 호환 API) |
| D. `wretch` | ~6 KB | 없음 | 미들웨어 | ❌ | 높음 (체이닝 API) |

### 권장: **옵션 A — 네이티브 fetch + 자작 wrapper**

**근거:**
1. **공급망 위험 제거 최대치** — 신규 의존성 0개. supply chain 자체를 끊어냄.
2. **callsite 85건 전혀 수정 불필요** — `client.ts` 한 파일만 재작성하면 끝.
3. **인터셉터 로직(401 refresh + 큐잉)** 그대로 보존 가능.
4. `onUploadProgress` 1건만 별도 XHR 헬퍼로 처리 (sftp.ts 내부 캡슐화).
5. 최신 브라우저(Chrome/Edge/Safari/Firefox 모두 fetch + AbortController 지원).

옵션 C(`redaxios`)도 차선책으로 고려 가능하지만, **공급망 사고 직후 새 의존성을 추가하는 것 자체가 리스크**이므로 의존성 0인 옵션 A를 채택.

---

## 3. 구현 계획

### Phase 1 — `client.ts` 재작성 (axios → fetch wrapper)

**파일**: `frontend/src/api/client.ts` (전면 교체)

**요구 인터페이스 (기존 callsite와 100% 호환)**:

```ts
interface RequestConfig {
  params?: Record<string, unknown>
  headers?: Record<string, string>
  signal?: AbortSignal
  // sftp 업로드용 (선택)
  onUploadProgress?: (e: { loaded: number; total: number }) => void
}

interface Response<T = unknown> {
  data: T
  status: number
  headers: Headers
}

interface HttpClient {
  get<T = unknown>(url: string, config?: RequestConfig): Promise<Response<T>>
  post<T = unknown>(url: string, data?: unknown, config?: RequestConfig): Promise<Response<T>>
  put<T = unknown>(url: string, data?: unknown, config?: RequestConfig): Promise<Response<T>>
  patch<T = unknown>(url: string, data?: unknown, config?: RequestConfig): Promise<Response<T>>
  delete<T = unknown>(url: string, config?: RequestConfig): Promise<Response<T>>
  defaults: { baseURL: string }
}
```

**구현 핵심**:

1. **URL 빌더** — `baseURL + url + (params → URLSearchParams)`
2. **바디 직렬화** — `FormData`면 그대로 (Content-Type 자동), 그 외엔 `JSON.stringify` + `application/json`
3. **요청 인터셉터 (Authorization)** — fetch 호출 직전 헤더에 주입
4. **응답 인터셉터 (401 refresh + 큐잉)** — 기존 axios 로직을 fetch 기반으로 옮김:
   - 401 + `_retry` 미설정 → refresh 시도
   - `isRefreshing` 플래그 + `waitQueue`로 동시 401 처리 (기존과 동일)
   - refresh 실패 → `localStorage.clear()` + `/login` 리다이렉트
   - **이미 `/login` 페이지면 리다이렉트 스킵** (직전 수정사항 보존)
5. **에러 객체** — fetch는 4xx/5xx에서 throw하지 않으므로 wrapper에서 `Error` 객체에 `{ response: { status, data } }` 형태로 채워 throw → 기존 catch 로직(`error.response?.status`)이 동일하게 동작
6. **`defaults.baseURL`** — 객체 노출 (sftp.ts:34에서 읽음)

**삭제 항목**:
- `import axios, { type AxiosInstance, type InternalAxiosRequestConfig } from 'axios'`

### Phase 2 — `sftp.ts` 업로드 진행률 처리

`onUploadProgress`는 fetch 미지원. 두 가지 선택지:

**옵션 (i) — 동일 wrapper 내에서 자동 분기 (권장)**
- `client.ts` wrapper 내부에서 `config.onUploadProgress`가 있으면 fetch 대신 `XMLHttpRequest`로 전송.
- 호출자(`sftp.ts`)는 변경 불필요.

**옵션 (ii) — sftp.ts 직접 XHR 호출**
- wrapper는 fetch 단순화, sftp.ts에서만 별도 XHR 헬퍼 작성.
- 인증 헤더/리프레시 로직을 별도로 신경써야 함.

→ **옵션 (i) 채택**. wrapper 내부에 `xhrUpload()` private 함수 추가, 같은 인터셉터(Authorization, 401 처리)를 공유.

### Phase 3 — `client.test.ts` 수정

기존 테스트는 `vi.spyOn(axios, 'post')`로 refresh를 mock. axios 제거 후엔:

- 옵션 1: **MSW 핸들러로 `/api/auth/refresh`** 응답 mock (가장 자연스러움)
- 옵션 2: 전역 `fetch`를 vi.spyOn으로 mock

→ **옵션 1 채택**. `server.use(http.post('/api/auth/refresh', ...))` 한 줄 추가로 대체.

테스트 시나리오 자체(401 → refresh → 재시도 성공)는 동일 유지.

### Phase 4 — 패키지 제거

```bash
cd frontend
npm uninstall axios
```

`package.json`에서 axios 항목 사라짐 + `package-lock.json` 갱신.

`node_modules/axios` 폴더 강제 삭제 후 `npm ci` 권장.

### Phase 5 — 검증

순서대로 실행:

1. **타입 체크**: `npm run build` → TS 에러 0
2. **Lint**: `npm run lint` → 에러 0
3. **단위 테스트**: `npm test` → 76개 전체 통과 (특히 `client.test.ts`)
4. **E2E**: `npm run test:e2e` → 112개 전체 통과
5. **수동 통합 테스트** (현재 기동된 백엔드 + 프론트):
   - 로그인 → 대시보드
   - 401 자동 리프레시 시나리오 (토큰 만료 강제)
   - SFTP 업로드 진행률 표시 확인 (FileBrowser 페이지)
   - SSO providers 호출 시 무한 루프 미발생

### Phase 6 — 잔여 정리

- `node_modules` 내 `axios` 흔적 grep (`grep -r "axios" node_modules/.package-lock.json`)
- 다른 의존성이 axios를 trans-dep로 가져오는지 확인:
  ```bash
  npm ls axios
  ```
  → 만약 trans-dep에 남으면 `overrides`로 차단:
  ```json
  { "overrides": { "axios": "npm:noop-package@1.0.0" } }
  ```
  또는 해당 상위 의존성 자체를 검토/교체.
- CHANGELOG / README 반영

---

## 4. 위험 요소 & 대응

| 위험 | 가능성 | 대응 |
|------|--------|------|
| 인터셉터 동시 401 큐잉 버그 | 중 | 기존 로직을 라인 단위로 포팅, `client.test.ts`로 회귀 검증 |
| `FormData` 자동 Content-Type 처리 누락 | 중 | wrapper에서 `body instanceof FormData`이면 Content-Type 헤더 미설정 |
| 에러 객체 형상(`error.response?.status`) 호환성 | 높음 | wrapper에서 axios 형태 모방 (`Error` 인스턴스에 `response` 프로퍼티 부착) |
| 업로드 진행률 회귀 | 낮음 | XHR 폴백 동작을 SFTP 페이지에서 수동 확인 |
| 기타 trans-dep로 axios 잔존 | 중 | `npm ls axios`로 확인 후 overrides 처리 |

---

## 5. 작업 순서 요약

```
1. plan/axios-change.md 검토 및 승인
2. client.ts 재작성 (fetch wrapper + 인터셉터 + XHR 업로드 폴백)
3. client.test.ts 수정 (MSW로 refresh mock 전환)
4. npm uninstall axios → npm ci
5. npm run build / lint / test / test:e2e 전체 통과 확인
6. 수동 통합 테스트 (로그인, 401 리프레시, SFTP 업로드)
7. npm ls axios 로 trans-dep 검증, 필요 시 overrides
8. 커밋: "security: axios 제거 및 fetch 기반 wrapper로 대체 (supply chain 대응)"
```

---

## 6. 영향 범위 체크리스트

- [x] Backend 영향 없음 (httpx 사용)
- [x] Playwright E2E 영향 없음 (`page.route()` 기반)
- [x] MSW 핸들러 변경 불필요
- [ ] **수정 파일**: `frontend/src/api/client.ts`, `frontend/src/api/client.test.ts`, `frontend/package.json`, `frontend/package-lock.json`
- [ ] **callsite 85건 (api/*.ts)**: 무변경 (wrapper가 axios API 호환)
- [ ] **번들 크기 감소**: axios ~13 KB(min+gz) 제거 → 약간의 성능 이득
