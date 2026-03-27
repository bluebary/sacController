# SAC Frontend 구현 계획서

> 기반 문서: plan/plan.md (전략/의사결정), Document/idea.md (기능 정의서)
> 개발 순서: Phase F1 → F2 → F3 → F4
> 착수 조건: 각 Phase의 대응 Backend Phase가 완료된 후 착수

---

## 프레임워크: React + TypeScript (확정)

### 선정 근거

1. Xterm.js, guacamole-common-js 통합 레퍼런스가 가장 풍부
2. 관리 콘솔 UI 라이브러리(Ant Design) 품질이 우수
3. 장기 유지보수 인력 풀이 가장 넓어 팀 확장/인수인계에 유리

### 기술 스택

| 항목 | 기술 | 선정 근거 |
|---|---|---|
| 프레임워크 | **React + TypeScript** | Xterm.js/guacamole-common-js 통합에 가장 검증된 조합 |
| 빌드 도구 | **Vite** | CRA 지원 종료, React 공식 권장 빌드 도구 |
| 라우팅 | **React Router v7** | SPA 라우팅 사실상 표준 |
| 서버 상태 | **TanStack Query (React Query)** | API 캐싱, 자동 갱신, 로딩/에러 상태 관리 |
| 클라이언트 상태 | **Zustand** | 경량, 보일러플레이트 최소, 세션 상태 관리에 적합 |
| UI 컴포넌트 | **Ant Design 5** | 테이블/폼/트리/대시보드 등 관리 콘솔에 최적화 |
| HTTP 클라이언트 | **Axios** + TanStack Query | JWT 인터셉터, 토큰 갱신 자동화 |
| WebSocket | **네이티브 WebSocket API** | Xterm.js/Guacamole 연동 시 직접 제어 필요 |

### 핵심 프론트엔드 라이브러리

| 라이브러리 | 용도 | 비고 |
|---|---|---|
| `@xterm/xterm` (v5.x) | WebSSH/Telnet 터미널 렌더링 | 네임스페이스 변경됨 (기존 `xterm`) |
| `@xterm/addon-fit` | 터미널 자동 크기 조정 | xterm.js 버전 호환성 확인 |
| `@xterm/addon-web-links` | 터미널 내 URL 클릭 | 선택적 |
| `guacamole-common-js` | RDP 화면 렌더링 | Apache 공식 릴리즈 |

---

## Phase F1: MVP Frontend

> 구현 계획: [implement_plan_20260327_006_F4H9K1.md](implement_plan_20260327_006_F4H9K1.md)
> 목표: Backend MVP(Phase B1-3)에 대응하는 웹 UI 제공.
> 선행 조건: **Phase B1-3 완료** (인증 API, 자산 API, 프록시 WebSocket, 감사 API 모두 동작)
> 완료 기준: 브라우저에서 로그인 → 서버 선택 → SSH/RDP 접속 → 로그 조회까지 전체 흐름 동작

### Todo

- [ ] **프론트엔드 프로젝트 초기화**
  - React + TypeScript + Vite 스캐폴딩
  - 디렉터리 구조 설계 (pages/, components/, hooks/, api/, stores/)
  - API 클라이언트 설정 (JWT 자동 첨부, 토큰 갱신 인터셉터)
  - 라우팅 설정 (React Router)

- [ ] **로그인 및 MFA 인증 화면**
  - 로그인 폼 (username + password)
  - MFA 단계 분기 (TOTP 입력 / 이메일 코드 입력)
  - TOTP 초기 설정 화면 (QR 코드 표시 + 복구 코드)
  - JWT 토큰 관리 (localStorage/httpOnly cookie)
  - 세션 만료 처리 (자동 로그아웃 + 리다이렉트)

- [ ] **기본 관리 콘솔 레이아웃**
  - 사이드바 네비게이션 (대시보드, 서버, 사용자, 역할, 로그)
  - 상단 헤더 (사용자 정보, 로그아웃)
  - 반응형 레이아웃

- [ ] **대시보드**
  - 현재 활성 세션 수 표시
  - 최근 접속 로그 요약
  - 서버 상태 요약 (온라인/오프라인)
  - 최근 알림/이벤트

- [ ] **서버 관리 UI**
  - 서버 목록 (테이블, 검색/필터/정렬)
  - 서버 등록/수정/삭제 폼
  - 서버 그룹/태그 관리
  - 서버 연결 테스트 버튼
  - 서버 계정 매핑 관리

- [ ] **사용자/그룹 관리 UI**
  - 사용자 목록 + CRUD
  - 사용자별 역할 할당
  - 사용자별 MFA 상태 표시
  - 비밀번호 초기화

- [ ] **권한 관리 UI**
  - 역할(Role) 목록 + CRUD
  - 역할별 권한(Permission) 설정
  - 서버 그룹별 접근 정책 설정
  - IP 기반 접근 정책 관리

- [ ] **웹 터미널 UI (Xterm.js — SSH/Telnet)**
  - Xterm.js 터미널 컴포넌트
  - WebSocket 연결 관리 (`/ws/ssh/{session_id}`, `/ws/telnet/{session_id}`)
  - 터미널 크기 자동 조정 (addon-fit)
  - 접속 가능한 서버 목록에서 선택 → 세션 생성 → 터미널 연결
  - 세션 종료 처리 (탭 닫기, 명시적 종료)
  - 복수 세션 탭 지원

- [ ] **웹 RDP UI (Guacamole Client)**
  - guacamole-common-js 기반 RDP 캔버스 컴포넌트
  - WebSocket 연결 관리 (`/ws/rdp/{session_id}`)
  - 키보드/마우스 입력 전달
  - 화면 크기 조정
  - 클립보드 연동 (텍스트)

- [ ] **로그 조회 UI**
  - 접근 로그 테이블 (필터: 사용자, 서버, 기간, 결과)
  - 명령어 로그 테이블 (필터: 세션, 키워드, 기간)
  - 페이지네이션

### 핵심 코드 구조

```
frontend/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   ├── client.ts          # Axios 인스턴스 + 인터셉터
│   │   ├── auth.ts            # 인증 API
│   │   ├── servers.ts         # 서버 관리 API
│   │   ├── users.ts           # 사용자 관리 API
│   │   ├── roles.ts           # 역할/권한 API
│   │   └── logs.ts            # 로그 조회 API
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Sidebar.tsx
│   │   │   ├── Header.tsx
│   │   │   └── MainLayout.tsx
│   │   ├── terminal/
│   │   │   ├── XtermTerminal.tsx    # Xterm.js 래퍼 컴포넌트
│   │   │   └── TerminalTabs.tsx     # 복수 세션 탭
│   │   ├── rdp/
│   │   │   └── GuacamoleDisplay.tsx # guacamole-common-js 래퍼
│   │   └── common/
│   │       ├── DataTable.tsx
│   │       └── SearchFilter.tsx
│   ├── pages/
│   │   ├── Login.tsx
│   │   ├── MfaSetup.tsx
│   │   ├── Dashboard.tsx
│   │   ├── Servers.tsx
│   │   ├── Users.tsx
│   │   ├── Roles.tsx
│   │   ├── Terminal.tsx         # SSH/Telnet 접속 페이지
│   │   ├── RemoteDesktop.tsx    # RDP 접속 페이지
│   │   └── Logs.tsx
│   ├── hooks/
│   │   ├── useAuth.ts
│   │   ├── useWebSocket.ts
│   │   └── useTerminal.ts
│   └── stores/
│       ├── authStore.ts
│       └── sessionStore.ts
```

```tsx
// src/components/terminal/XtermTerminal.tsx — Xterm.js 래퍼 (개념 구조)
import { useEffect, useRef } from 'react';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';

interface Props {
  sessionId: string;
  wsUrl: string;
}

export function XtermTerminal({ sessionId, wsUrl }: Props) {
  const termRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!termRef.current) return;

    const term = new Terminal({ cursorBlink: true, fontSize: 14 });
    const fitAddon = new FitAddon();
    term.loadAddon(fitAddon);
    term.open(termRef.current);
    fitAddon.fit();

    const ws = new WebSocket(wsUrl);
    ws.binaryType = 'arraybuffer';

    ws.onmessage = (event) => {
      term.write(new Uint8Array(event.data));
    };

    term.onData((data) => {
      ws.send(new TextEncoder().encode(data));
    });

    const onResize = () => fitAddon.fit();
    window.addEventListener('resize', onResize);

    return () => {
      window.removeEventListener('resize', onResize);
      ws.close();
      term.dispose();
    };
  }, [sessionId, wsUrl]);

  return <div ref={termRef} style={{ width: '100%', height: '100%' }} />;
}
```

```tsx
// src/components/rdp/GuacamoleDisplay.tsx — Guacamole RDP 래퍼 (개념 구조)
import { useEffect, useRef } from 'react';
import Guacamole from 'guacamole-common-js';

interface Props {
  sessionId: string;
  wsUrl: string;
}

export function GuacamoleDisplay({ sessionId, wsUrl }: Props) {
  const displayRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!displayRef.current) return;

    const tunnel = new Guacamole.WebSocketTunnel(wsUrl);
    const client = new Guacamole.Client(tunnel);

    displayRef.current.appendChild(client.getDisplay().getElement());
    client.connect();

    // 키보드/마우스 이벤트 바인딩
    const keyboard = new Guacamole.Keyboard(document);
    keyboard.onkeydown = (keysym) => client.sendKeyEvent(1, keysym);
    keyboard.onkeyup = (keysym) => client.sendKeyEvent(0, keysym);

    const mouse = new Guacamole.Mouse(client.getDisplay().getElement());
    mouse.onmousedown = mouse.onmouseup = mouse.onmousemove = (mouseState) => {
      client.sendMouseState(mouseState);
    };

    return () => {
      client.disconnect();
      keyboard.reset();
    };
  }, [sessionId, wsUrl]);

  return <div ref={displayRef} style={{ width: '100%', height: '100%' }} />;
}
```

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 로그인/MFA | 전체 인증 흐름 UI 동작 |
| 대시보드 | 실시간 현황 표시 |
| 서버 관리 | CRUD + 그룹/태그 관리 동작 |
| WebSSH | Xterm.js로 SSH 접속 + 명령어 실행 |
| WebRDP | Guacamole로 RDP 화면 표시 + 입력 |
| 권한 관리 | 역할/정책 설정 UI 동작 |
| 로그 조회 | 접근/명령어 로그 필터링 + 페이지네이션 |

---

## Phase F2: 강화 Frontend

> 구현 계획: [implement_plan_20260327_007_G8L2V6.md](implement_plan_20260327_007_G8L2V6.md)
> 목표: Backend Phase B2 기능에 대응하는 UI 제공.
> 선행 조건: **Phase B2 완료** + Phase F1 완료
> 완료 기준: 세션 녹화 재생, 명령어 필터 관리, 권한 상승, 파일 전송 UI 동작

### Todo

- [ ] **세션 녹화 재생 UI (관리자 전용)**
  - 녹화 목록 페이지 (세션별 검색/필터)
  - SSH/Telnet 녹화 재생 (asciinema-player 또는 Xterm.js 기반 재생기)
  - RDP 녹화 재생 (Guacamole recording player)
  - 타임라인 컨트롤 (재생/일시정지/배속/탐색)

- [ ] **실시간 세션 모니터링 대시보드**
  - 활성 세션 실시간 목록 (WebSocket 기반 업데이트)
  - 세션 상세 정보 (사용자, 서버, 접속 시간, 프로토콜)
  - 세션 화면 미러링 (관리자가 사용자 터미널/RDP 실시간 관찰)
  - 세션 강제 종료 버튼

- [ ] **명령어 필터 관리 UI**
  - 필터 규칙 목록 + CRUD
  - 화이트리스트/블랙리스트 분류
  - 패턴 테스트 (입력한 명령어가 필터에 걸리는지 미리보기)

- [ ] **권한 상승 요청/승인 UI**
  - 사용자: 웹에서 권한 상승 요청 폼 (서버, 사유 입력)
  - 관리자: 대기 중인 요청 목록 + 승인/거부 버튼 + 허용 시간 지정
  - 요청 상태 실시간 업데이트
  - 요청/승인 이력 조회

- [ ] **파일 전송 UI (Web SFTP)**
  - 파일 브라우저 (원격 서버 디렉터리 탐색)
  - 드래그 앤 드롭 업로드
  - 파일 다운로드
  - 전송 진행률 표시
  - 파일 전송 로그 조회

- [ ] **알림 설정 UI**
  - 알림 채널 관리 (이메일, Webhook URL 설정)
  - 알림 규칙 설정 (어떤 이벤트에 어떤 채널로)
  - 알림 이력 조회

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 세션 재생 | SSH/RDP 녹화 파일 타임라인 재생 동작 |
| 실시간 모니터링 | 활성 세션 관찰 + 강제 종료 동작 |
| 명령어 필터 | 필터 CRUD + 패턴 테스트 동작 |
| 권한 상승 | 요청 → 승인 → 상태 반영 전체 UI 흐름 |
| SFTP | 파일 탐색 + 업/다운로드 동작 |

---

## Phase F3: 엔터프라이즈 Frontend

> 구현 계획: [implement_plan_20260327_009_J6W4M7.md](implement_plan_20260327_009_J6W4M7.md)
> 목표: Backend Phase B3 기능에 대응하는 UI 제공.
> 선행 조건: **Phase B3 완료** + Phase F2 완료

### Todo

- [ ] **SSO 로그인 UI**
  - SSO 제공자 선택 화면 (LDAP/SAML/OIDC)
  - SAML/OIDC 리다이렉트 흐름 처리
  - SSO 설정 관리 UI (관리자)

- [ ] **승인 워크플로우 UI**
  - 접근 요청 폼 (사용자 → 관리자)
  - 승인 대기열 대시보드 (관리자)
  - 승인/거부 + 사유 입력
  - 요청 상태 추적 타임라인

- [ ] **비밀번호 볼트 관리 UI**
  - 서버 계정별 비밀번호 관리
  - 로테이션 스케줄 설정
  - 로테이션 이력 조회
  - 수동 로테이션 트리거

- [ ] **감사 리포트 조회/다운로드 UI**
  - 리포트 목록 (일간/주간/월간)
  - 리포트 미리보기
  - PDF/Excel 다운로드
  - 리포트 생성 스케줄 설정

- [ ] **SIEM 연동 설정 UI**
  - ElasticSearch 연결 설정
  - 로그 전송 상태 모니터링

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| SSO | SSO 로그인 전체 흐름 동작 |
| 승인 워크플로우 | 요청 → 승인 → 적용 UI 흐름 |
| 비밀번호 볼트 | 볼트 관리 + 로테이션 동작 |
| 리포트 | 리포트 생성 + PDF 다운로드 |

---

## Phase F4: 고도화 (별도 요청 시에만 구현)

> 구현 계획: [implement_plan_20260327_008_H3P5Y9.md](implement_plan_20260327_008_H3P5Y9.md)
> Phase B4에 대응. 상세 계획은 Phase F3 완료 후 수립.

- [ ] SMS MFA 설정 UI
- [ ] 이상 접근 탐지 대시보드
- [ ] Slack 알림 채널 설정
- [ ] API 키 관리 UI
- [ ] LLM 기반 정책 위반 분석 대시보드
- [ ] 대화형 챗봇 UI
