# Qwen Vision Agent — UML 다이어그램

다이어그램은 [Mermaid](https://mermaid.js.org/) 문법으로 작성되어 있으며,
GitHub·대부분의 Markdown 뷰어에서 렌더링된다.

## 1. 컴포넌트 다이어그램

시스템의 주요 모듈과 의존 관계.

```mermaid
graph TD
    subgraph Frontend["프론트엔드 (React + Vite)"]
        APP[App.tsx]
        APITS[api.ts]
        APP --> APITS
    end

    subgraph Backend["백엔드 (FastAPI)"]
        MAIN_API[api/main.py<br/>앱 진입점·lifespan]
        ROUTES[api/routes.py<br/>라우트]
        STATE[api/state.py<br/>전역 상태·GPU 락]
        SCHEMAS[api/schemas.py<br/>Pydantic 스키마]

        subgraph Domain["도메인 계층 (src/)"]
            PIPELINE[pipeline.py]
            CAPTIONER[captioner.py]
            KEYWORD[keyword_extractor.py]
            SEARCHER[searcher.py]
            SUMMARIZER[summarizer.py]
            MODELLOADER[model_loader.py]
            FILEIO[file_io.py]
            UTILS[utils.py]
        end

        CONFIG[config.py]
        CLI[main.py CLI]
    end

    EXTMODEL[(Qwen3.5-2B<br/>로컬 GPU)]
    DDG[(DuckDuckGo)]

    APITS -->|HTTP / SSE| ROUTES
    MAIN_API --> ROUTES
    MAIN_API --> STATE
    MAIN_API --> MODELLOADER
    ROUTES --> STATE
    ROUTES --> SCHEMAS
    ROUTES --> PIPELINE
    CLI --> PIPELINE
    CLI --> MODELLOADER

    PIPELINE --> CAPTIONER
    PIPELINE --> KEYWORD
    PIPELINE --> SEARCHER
    PIPELINE --> SUMMARIZER
    PIPELINE --> FILEIO

    CAPTIONER --> MODELLOADER
    KEYWORD --> MODELLOADER
    SUMMARIZER --> MODELLOADER

    MODELLOADER --> EXTMODEL
    SEARCHER --> DDG

    CAPTIONER -.-> CONFIG
    KEYWORD -.-> CONFIG
    SEARCHER -.-> CONFIG
    SUMMARIZER -.-> CONFIG
    MODELLOADER -.-> CONFIG
    FILEIO -.-> CONFIG
```

## 2. 클래스 / 모듈 다이어그램

백엔드의 클래스와 주요 모듈 함수.

```mermaid
classDiagram
    class AppState {
        +bool ready
        +str~None~ load_error
        +asyncio.Lock gpu_lock
    }

    class GpuInfo {
        +bool available
        +str device
        +float allocated_gb
        +float reserved_gb
        +float total_gb
        +float free_gb
    }

    class StatusResponse {
        +bool ready
        +str load_error
        +GpuInfo gpu
    }

    class SearchResult {
        +str title
        +str url
        +str snippet
    }

    class AnalyzeResult {
        +str caption
        +list~str~ keywords
        +list~SearchResult~ search_results
        +str summary
        +str error
    }

    class ModelLoader {
        <<module>>
        -_model
        -_processor
        +load_model()
        +get_model()
    }

    class Pipeline {
        <<module>>
        +STEPS
        +stream_pipeline(image, text, save) generator
        +run_pipeline(image, text, save) dict
    }

    class Captioner {
        <<module>>
        +generate_caption(image) str
    }

    class KeywordExtractor {
        <<module>>
        +extract_keywords(text) list~str~
        -_extract_with_regex(text) list~str~
    }

    class Searcher {
        <<module>>
        -_cache
        +search_web(keywords) list~dict~
    }

    class Summarizer {
        <<module>>
        +summarize(query, search_results) str
    }

    class FileIO {
        <<module>>
        +save_result(result, filename) str
        +load_result(filename) dict
    }

    StatusResponse --> GpuInfo
    AnalyzeResult --> SearchResult
    Pipeline --> Captioner
    Pipeline --> KeywordExtractor
    Pipeline --> Searcher
    Pipeline --> Summarizer
    Pipeline --> FileIO
    Captioner --> ModelLoader
    KeywordExtractor --> ModelLoader
    Summarizer --> ModelLoader
```

## 3. 시퀀스 다이어그램 — 분석 요청 (웹 / SSE)

이미지+텍스트를 제출했을 때의 전체 흐름.

```mermaid
sequenceDiagram
    actor User as 사용자
    participant FE as 프론트엔드<br/>(App.tsx / api.ts)
    participant Route as /api/analyze
    participant Lock as gpu_lock
    participant Gen as stream_pipeline
    participant Model as Qwen3.5-2B
    participant DDG as DuckDuckGo

    User->>FE: 이미지/텍스트 입력 후 "분석 시작"
    FE->>Route: POST /api/analyze (multipart)
    Route->>Route: 모델 ready 확인, 이미지 디코딩·검증

    alt 락이 이미 잡힘
        Route-->>FE: SSE: queued
    end

    Route->>Lock: acquire
    Route->>Gen: 제너레이터 생성

    Note over Route,Gen: 각 next()는 스레드풀에서 실행

    Gen-->>FE: SSE: step_start(caption)
    Gen->>Model: generate_caption(image)
    Model-->>Gen: 캡션
    Gen-->>FE: SSE: step_done(caption)

    Gen-->>FE: SSE: step_start(keywords)
    Gen->>Model: extract_keywords(text)
    Model-->>Gen: 키워드[]
    Gen-->>FE: SSE: step_done(keywords)

    Gen-->>FE: SSE: step_start(search)
    Gen->>DDG: search_web(keywords)
    DDG-->>Gen: 검색 결과[]
    Gen-->>FE: SSE: step_done(search)

    Gen-->>FE: SSE: step_start(summary)
    Gen->>Model: summarize(query, results)
    Model-->>Gen: 요약
    Gen-->>FE: SSE: step_done(summary)

    Gen->>Gen: save_result() → outputs/*.json
    Gen-->>FE: SSE: done(result)
    Route->>Lock: release
    FE-->>User: 결과 카드 렌더링
```

## 4. 시퀀스 다이어그램 — 서버 기동 및 모델 로딩

```mermaid
sequenceDiagram
    participant Uvicorn
    participant Lifespan as api/main.py lifespan
    participant Thread as 백그라운드 스레드
    participant State as AppState
    participant FE as 프론트엔드

    Uvicorn->>Lifespan: 앱 시작
    Lifespan->>Thread: run_in_executor(load_model)
    Lifespan-->>Uvicorn: 즉시 요청 수신 가능

    par 모델 로딩 (백그라운드)
        Thread->>Thread: Qwen3.5-2B 로딩 (~수십 초)
        alt 성공
            Thread->>State: ready = True
        else 실패
            Thread->>State: load_error = 메시지
        end
    and 프론트엔드 폴링
        loop 3초 간격
            FE->>State: GET /api/status
            State-->>FE: { ready, load_error, gpu }
        end
    end

    Note over FE: ready=true 시 "분석 시작" 버튼 활성화
```

## 5. 상태 다이어그램 — 파이프라인 단계

프론트엔드 진행 체크리스트에서 각 단계가 갖는 상태(`StepState`).

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running: step_start
    pending --> skipped: step_skipped
    running --> done: step_done
    running --> error: step_error
    done --> [*]
    skipped --> [*]
    error --> [*]

    note right of skipped
        예: 이미지 미입력 시
        caption 단계 건너뜀
    end note
    note right of error
        단계 실패해도
        파이프라인은 계속 진행
    end note
```

## 6. 액티비티 다이어그램 — 파이프라인 분기 로직

```mermaid
flowchart TD
    START([입력: 이미지 / 텍스트]) --> CHECK{이미지 또는<br/>텍스트 존재?}
    CHECK -->|둘 다 없음| ERR[ValueError]
    CHECK -->|있음| HASIMG{이미지 있음?}

    HASIMG -->|예| CAPTION[캡션 생성]
    HASIMG -->|아니오| SKIPCAP[캡션 건너뜀]

    CAPTION --> QTEXT[query_text 결정<br/>caption / text / 둘 결합]
    SKIPCAP --> QTEXT

    QTEXT --> HASQ{query_text<br/>존재?}
    HASQ -->|아니오| DONE([done: 빈 결과])
    HASQ -->|예| KW[키워드 추출]

    KW --> KWOK{LLM 추출<br/>유효?}
    KWOK -->|예| SEARCH
    KWOK -->|아니오| REGEX[regex 폴백<br/>→ 원문 50자]
    REGEX --> SEARCH[웹 검색]

    SEARCH --> SUM[요약 생성]
    SUM --> SAVE{save=true?}
    SAVE -->|예| WRITE[JSON 저장]
    SAVE -->|아니오| DONE2
    WRITE --> DONE2([done: 최종 결과])
```
