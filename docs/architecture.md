# Qwen Vision Agent — 아키텍처

## 1. 개요

Qwen Vision Agent는 이미지 또는 텍스트를 입력받아, 로컬 VLM(Vision-Language Model)으로
캡션을 생성하고, 키워드를 추출하여 웹을 검색한 뒤, 검색 결과를 요약해 돌려주는
single-user 웹 애플리케이션이다.

- **모델**: `Qwen/Qwen3.5-2B` (VLM, 2B 파라미터) — 로컬 GPU에서 추론
- **하드웨어 전제**: RTX 4060 8GB VRAM (모델 ~4GB 점유)
- **구성**: FastAPI 백엔드 + React/Vite 프론트엔드, CLI 진입점 별도 제공

## 2. 처리 파이프라인

입력은 4단계 파이프라인을 거친다. 각 단계는 식별자(`caption`, `keywords`,
`search`, `summary`)를 가지며 프론트엔드 진행 표시와 1:1로 대응한다.

```
이미지 ──┐
         ├─▶ [1] 캡션 생성 ──▶ [2] 키워드 추출 ──▶ [3] 웹 검색 ──▶ [4] 요약 생성 ──▶ 결과
텍스트 ──┘     (이미지 시)        (VLM)             (DuckDuckGo)      (VLM)
```

| 단계 | 모듈 | 동작 | 폴백 |
|------|------|------|------|
| 1. 캡션 | `src/captioner.py` | 이미지 → VLM 캡션. 이미지 없으면 건너뜀 | 실패 시 텍스트 입력으로 대체 |
| 2. 키워드 | `src/keyword_extractor.py` | 캡션/텍스트 → 검색 키워드 1~5개 | LLM 실패 시 regex 추출 → 원문 앞 50자 |
| 3. 검색 | `src/searcher.py` | DuckDuckGo 텍스트 검색, 인메모리 캐시 | 실패 시 빈 리스트 |
| 4. 요약 | `src/summarizer.py` | 검색 결과 종합 요약(한국어) | 검색 결과 없으면 안내 문구 |

**입력 결합 규칙**: 이미지와 텍스트가 모두 있으면 `"{text} {caption}"`을 키워드 추출
입력으로 사용한다. 캡션이 실패하고 텍스트도 없으면 파이프라인을 조기 종료한다.

**오류 처리 철학**: 각 단계는 독립적으로 try/except 처리되며, 한 단계가 실패해도
파이프라인은 중단되지 않고 폴백 값으로 계속 진행한다. 오류는 `result["error"]`에 누적된다.

## 3. 컴포넌트 구조

```
qwen-vision-agent/
├── backend/
│   ├── api/                  # FastAPI 웹 계층
│   │   ├── main.py           # 앱 진입점, lifespan(모델 백그라운드 로딩), CORS
│   │   ├── routes.py         # /api/status, /api/analyze(SSE)
│   │   ├── state.py          # 전역 상태(ready 플래그, GPU 직렬화 락)
│   │   └── schemas.py        # Pydantic 응답 스키마
│   ├── src/                  # 도메인 로직 (웹/CLI 공유)
│   │   ├── model_loader.py   # 모델·프로세서 로딩 및 프로세스 전역 캐싱
│   │   ├── captioner.py      # [1] 이미지 캡션
│   │   ├── keyword_extractor.py  # [2] 키워드 추출 (+regex 폴백)
│   │   ├── searcher.py       # [3] DuckDuckGo 검색 (+캐시)
│   │   ├── summarizer.py     # [4] 요약 생성
│   │   ├── pipeline.py       # 파이프라인 오케스트레이션 (stream/run)
│   │   ├── file_io.py        # 결과 JSON 저장/로드
│   │   └── utils.py          # 로거, GPU 메모리 조회
│   ├── prompts/              # 단계별 프롬프트 템플릿 (txt)
│   ├── outputs/              # 실행 결과 JSON
│   ├── config.py             # 전역 설정 상수
│   ├── main.py               # CLI 진입점
│   └── app.py                # (레거시) Gradio UI — 웹 MVP로 대체됨
├── frontend/                 # React 19 + Vite 6 + Tailwind 4.1
│   └── src/
│       ├── api.ts            # API 클라이언트, SSE 파서
│       ├── App.tsx           # 단일 페이지 UI
│       └── main.tsx          # React 진입점
├── docs/                     # 문서 (본 파일 포함)
└── run.sh                    # 백엔드+프론트엔드 동시 기동
```

### 계층 분리

- **웹 계층 (`api/`)**: HTTP/SSE, 입력 검증, 상태 관리. 도메인 로직을 알지 못함.
- **도메인 계층 (`src/`)**: 모델 추론과 파이프라인. 웹 프레임워크에 의존하지 않음 →
  CLI(`main.py`)와 웹(`api/`)이 동일한 `src/`를 재사용한다.
- **설정 (`config.py`)**: 모델 ID, 생성 토큰 수, 검색 파라미터, CORS, 업로드 제한 등
  모든 상수의 단일 출처.

## 4. 백엔드 런타임 설계

### 모델 로딩 — 논블로킹 기동

모델은 ~4GB로 로딩에 수십 초가 걸린다. FastAPI `lifespan`은 모델 로딩을
`run_in_executor`로 백그라운드 스레드에 위임하고, 서버는 즉시 요청을 받는다.
로딩 완료 시 `state.ready = True`, 실패 시 `state.load_error`에 메시지를 기록한다.

### GPU 직렬화

8GB VRAM은 동시 추론을 견디지 못한다. `state.gpu_lock`(`asyncio.Lock`)으로
한 번에 하나의 분석만 파이프라인을 실행하도록 직렬화한다. 락이 이미 잡혀 있으면
클라이언트에 `queued` 이벤트를 먼저 보낸다.

### SSE 스트리밍

`stream_pipeline()`은 **동기 제너레이터**로, 각 단계 사이에서 블로킹 작업
(LLM generation, 웹 검색)을 수행하고 진행 이벤트를 yield한다.

`/api/analyze` 라우트는 이 제너레이터의 `next()`를 `run_in_executor`로 스레드풀에
위임하여 호출한다. 그 결과 이벤트 루프를 막지 않으면서 각 단계가 끝나는 즉시
SSE 이벤트가 클라이언트로 흘러간다. 클라이언트 연결이 끊기면(`CancelledError`)
제너레이터를 `close()`하여 정리한다.

`run_pipeline()`은 같은 제너레이터를 끝까지 소비해 최종 dict만 반환하는
동기 래퍼로, CLI에서 사용한다.

## 5. API

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/health` | 프로세스 생존 확인 (모델 준비 여부 무관) |
| GET | `/api/status` | `ready`, `load_error`, GPU 메모리 상태 |
| POST | `/api/analyze` | 이미지/텍스트 분석, `text/event-stream`(SSE)로 진행 스트리밍 |

### SSE 이벤트 타입

| 이벤트 | 페이로드 | 의미 |
|--------|----------|------|
| `step_start` | `step` | 단계 시작 |
| `step_done` | `step`, `data` | 단계 완료 (결과 데이터 포함) |
| `step_skipped` | `step` | 단계 건너뜀 (예: 이미지 없음) |
| `step_error` | `step`, `message` | 단계 실패 (파이프라인은 계속) |
| `queued` | `message` | 다른 분석 진행 중, 대기 |
| `done` | `result` | 전체 완료, 최종 결과 |
| `fatal` | `message` | 스트림 치명적 오류 |

## 6. 프론트엔드 설계

- **단일 페이지 (`App.tsx`)**: 입력 패널(이미지 업로드 + 텍스트) / 결과 패널
  (캡션·키워드·검색·요약 카드)의 2열 레이아웃.
- **상태 폴링**: 3초마다 `/api/status`를 폴링해 모델 준비 여부와 GPU 상태를 표시.
  준비 전에는 분석 버튼이 비활성화된다.
- **SSE 수신**: `EventSource`는 GET만 지원하므로, multipart POST + `fetch` +
  `ReadableStream`으로 `text/event-stream`을 직접 파싱한다(`api.ts`의 `analyzeStream`).
  이벤트는 빈 줄(`\n\n`)로 구분하며, 비동기 제너레이터로 노출한다.
- **점진적 렌더링**: `step_done` 이벤트가 도착할 때마다 해당 결과 카드를 갱신하고
  진행 체크리스트의 아이콘을 변경한다.

## 7. 개발/실행

```bash
# conda 환경(py311_pt) 활성화 후
bash run.sh        # 백엔드 :8000 + 프론트엔드 :5173 동시 기동
```

- Vite dev 서버가 `/api` 요청을 `:8000`으로 프록시 → 개발 중 CORS 불필요.
- CLI 단독 실행: `python backend/main.py --image <경로> | --text <문자열>`

### 주요 버전 제약

- **transformers**: git main 브랜치 필수 (stable 릴리스는 `qwen3_5` 아키텍처 미지원).
- **PyTorch**: 2.8.0+cu128 (transformers main이 torch>=2.7 요구).
- **Node 18 고정**: Vite 6 (Vite 7은 Node 18 미지원), Tailwind `~4.1.18`
  (`@tailwindcss/oxide` 4.2.0+는 node>=20 요구).

## 8. 설계 결정 요약

| 결정 | 이유 |
|------|------|
| 동기 제너레이터 파이프라인 + executor 위임 | 단계별 SSE 스트리밍과 CLI 재사용을 한 코드로 |
| 모델 백그라운드 로딩 | ~수십 초 로딩이 서버 기동을 막지 않도록 |
| `asyncio.Lock` GPU 직렬화 | 8GB VRAM에서 동시 추론 불가 |
| 단계별 폴백(regex 키워드, 빈 검색 결과) | 한 단계 실패로 전체 분석이 무산되지 않도록 |
| 도메인 로직(`src/`)과 웹 계층(`api/`) 분리 | CLI·웹이 동일 로직 공유 |
| fetch+ReadableStream SSE 파싱 | multipart POST 필요 — `EventSource`는 GET 전용 |
