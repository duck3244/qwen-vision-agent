# Qwen Vision Agent

이미지나 텍스트를 입력하면 **Qwen3.5-2B** 멀티모달 모델로 이해한 뒤,
DuckDuckGo 웹 검색으로 관련 정보를 찾아 한국어로 요약해주는 에이전트입니다.

분석은 **캡션 → 키워드 → 검색 → 요약** 4단계 파이프라인으로 진행되며,
웹 UI에서는 각 단계의 진행 상황이 SSE로 실시간 스트리밍됩니다.

레포는 `backend/`(Python 파이프라인 + FastAPI)와 `frontend/`(React 웹 UI)로 구성됩니다.

## 데모

![Qwen Vision Agent 데모 화면](demo.png)

> 이미지를 업로드하면 캡션을 생성하고, 캡션에서 키워드를 뽑아 웹을 검색한 뒤
> 검색 결과를 종합해 요약합니다. 왼쪽 패널에서 단계별 진행 상황을 확인할 수 있습니다.

## 요구 사항

- Python 3.11+
- Node.js 18.x  *(Vite 6 / Tailwind 4.1 고정 — 상세 사유는 [`docs/architecture.md`](docs/architecture.md) 참고)*
- NVIDIA GPU (RTX 4060 8GB 이상 권장, VRAM ~4.1GB 사용)
- CUDA 12.1+
- PyTorch 2.7+

## 설치

```bash
# 1) 백엔드 의존성
cd backend
pip install -r requirements.txt

# 2) 프론트엔드 의존성
cd ../frontend
npm install
```

> `transformers`는 Qwen3.5 아키텍처 지원을 위해 git main 브랜치에서 설치됩니다.

## 사용법

### 웹 앱 (FastAPI + React)

```bash
# 백엔드와 프론트엔드를 한 번에 기동 (conda 환경 활성화 후)
bash run.sh
```

- 백엔드 API: http://localhost:8000  (`/docs`에서 OpenAPI 확인)
- 프론트엔드: http://localhost:5173

또는 개별 기동:

```bash
# 터미널 1 — 백엔드
cd backend && uvicorn api.main:app --host 0.0.0.0 --port 8000

# 터미널 2 — 프론트엔드
cd frontend && npm run dev
```

모델은 백엔드 기동 직후 백그라운드에서 로딩되며, 프론트엔드가 준비 상태를 폴링합니다.
분석 진행 상황(캡션 → 키워드 → 검색 → 요약)은 SSE로 단계별 스트리밍됩니다.

### CLI

```bash
cd backend

# 이미지 분석
python main.py --image path/to/image.jpg

# 텍스트 질문
python main.py --text "파이썬 비동기 프로그래밍"

# 이미지 + 텍스트 조합
python main.py --image photo.jpg --text "이 건물의 역사"

# 결과 파일 저장 안 함
python main.py --text "질문" --no-save
```

출력 예시:

```
============================================================
[캡션] This is a simple, flat graphic image featuring...
[키워드] flat image, geometric shapes, solid background
[검색] 5건의 결과
  - 제목1: https://...
  - 제목2: https://...
------------------------------------------------------------
[요약]
검색 결과를 바탕으로 한 한국어 종합 요약...
============================================================
```

### Gradio UI (레거시)

```bash
cd backend && python app.py
# http://localhost:7860 에서 접속
```

> Gradio UI는 웹 앱(FastAPI + React)으로 대체되었으며 참고용으로만 남아 있습니다.

## 파이프라인

```
입력 → [이미지? 캡션 생성 : 텍스트 직접 사용] → 키워드 추출 → DuckDuckGo 검색 → 결과 요약
```

1. **이미지 캡셔닝** — Qwen3.5-2B VLM으로 이미지 설명 생성 (~5초)
2. **키워드 추출** — LLM 기반 추출 + regex 폴백 (~1초)
3. **웹 검색** — DuckDuckGo API, 최대 5건 (인메모리 캐싱)
4. **요약** — 검색 결과를 한국어로 종합 요약 (~15초)

각 단계는 독립적으로 오류 처리되며, 한 단계가 실패해도 폴백 값으로 파이프라인이 계속됩니다.

## 문서

- [`docs/architecture.md`](docs/architecture.md) — 시스템 아키텍처, 런타임 설계, API 명세
- [`docs/uml.md`](docs/uml.md) — 컴포넌트·클래스·시퀀스·상태·액티비티 다이어그램 (Mermaid)

## 프로젝트 구조

```
├── run.sh                       # 백엔드 + 프론트엔드 동시 기동
├── demo.png                     # 데모 캡처 화면
├── docs/
│   ├── architecture.md          # 시스템 아키텍처
│   └── uml.md                   # UML 다이어그램
├── backend/
│   ├── api/
│   │   ├── main.py              # FastAPI 진입점 (lifespan 모델 로딩, CORS)
│   │   ├── routes.py            # /api/status, /api/analyze (SSE)
│   │   ├── schemas.py           # Pydantic 응답 스키마
│   │   └── state.py             # 모델 준비 상태 + GPU 락
│   ├── app.py                   # Gradio UI (레거시)
│   ├── main.py                  # CLI 진입점
│   ├── config.py                # 설정 상수
│   ├── src/
│   │   ├── model_loader.py      # 모델 로딩 (Qwen3_5ForConditionalGeneration)
│   │   ├── captioner.py         # 이미지 캡셔닝
│   │   ├── keyword_extractor.py # 키워드 추출
│   │   ├── searcher.py          # DuckDuckGo 검색
│   │   ├── summarizer.py        # 요약 생성
│   │   ├── pipeline.py          # 파이프라인 (run_pipeline / stream_pipeline)
│   │   ├── file_io.py           # 결과 저장/로드 (JSON)
│   │   └── utils.py             # GPU 모니터링, 로깅
│   ├── prompts/                 # 프롬프트 템플릿 (caption, keyword, summary)
│   ├── tests/                   # 유닛 테스트
│   └── outputs/                 # 결과 JSON 저장
└── frontend/
    ├── src/
    │   ├── App.tsx              # 메인 UI (입력 폼 + 단계 진행 + 결과 패널)
    │   ├── api.ts               # API 클라이언트 + SSE 파서
    │   └── main.tsx             # React 진입점
    ├── vite.config.ts           # Vite 6 + React + Tailwind, /api 프록시
    └── package.json
```

> 모델 가중치는 HuggingFace 기본 캐시(`~/.cache/huggingface/hub`)에 저장됩니다.

## 테스트

```bash
cd backend && python -m pytest tests/ -v
```

## 기술 스택

| 구분 | 기술 |
|------|------|
| 모델 | Qwen/Qwen3.5-2B (Gated DeltaNet + Sparse MoE) |
| 모델 클래스 | `Qwen3_5ForConditionalGeneration` |
| 프레임워크 | transformers (git main), PyTorch 2.7+ |
| 검색 | DuckDuckGo (`ddgs`) |
| 백엔드 | FastAPI + uvicorn, SSE 스트리밍 (`sse-starlette`) |
| 프론트엔드 | React 19 + Vite 6 + Tailwind CSS 4.1 (Node 18) |
| 정밀도 | BFloat16 |

## VRAM 사용량

| 항목 | 사용량 |
|------|--------|
| 모델 로딩 (BF16) | ~4.12 GB |
| 추론 시 (KV 캐시 포함) | ~4.13 GB |
| **여유 (8GB 기준)** | **~3.62 GB** |
