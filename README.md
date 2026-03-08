# Qwen Vision Agent

이미지나 텍스트를 입력하면 Qwen3.5-2B 멀티모달 모델로 이해한 뒤, DuckDuckGo 웹검색으로 관련 정보를 찾아 한국어로 요약해주는 에이전트입니다.

## 요구 사항

- Python 3.11+
- NVIDIA GPU (RTX 4060 8GB 이상 권장, VRAM ~4.1GB 사용)
- CUDA 12.1+
- PyTorch 2.4+

## 설치

```bash
# 가상환경 생성 및 의존성 설치
bash setup_env.sh

# 또는 수동 설치
pip install -r requirements.txt
```

> `transformers`는 Qwen3.5 아키텍처 지원을 위해 git main 브랜치(5.3.0.dev0+)에서 설치됩니다.

## 사용법

### CLI

```bash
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

### Gradio UI

```bash
python app.py
# http://localhost:7860 에서 접속
```

왼쪽 패널에서 이미지 업로드 또는 텍스트를 입력하고 "분석 시작" 버튼을 클릭하면, 오른쪽 패널에 캡션 / 키워드 / 검색 결과 / 요약이 순서대로 표시됩니다.

## 파이프라인

```
입력 → [이미지? 캡션 생성 : 텍스트 직접 사용] → 키워드 추출 → DuckDuckGo 검색 → 결과 요약
```

1. **이미지 캡셔닝** — Qwen3.5-2B VLM으로 이미지 설명 생성 (~5초)
2. **키워드 추출** — LLM 기반 추출 + regex 폴백 (~1초)
3. **웹 검색** — DuckDuckGo API, 최대 5건 (인메모리 캐싱)
4. **요약** — 검색 결과를 한국어로 종합 요약 (~15초)

## 프로젝트 구조

```
├── app.py                   # Gradio UI (port 7860)
├── main.py                  # CLI 진입점
├── config.py                # 설정 상수
├── src/
│   ├── model_loader.py      # 모델 로딩 (Qwen3_5ForConditionalGeneration)
│   ├── captioner.py         # 이미지 캡셔닝
│   ├── keyword_extractor.py # 키워드 추출
│   ├── searcher.py          # DuckDuckGo 검색
│   ├── summarizer.py        # 요약 생성
│   ├── pipeline.py          # 파이프라인 오케스트레이션
│   ├── file_io.py           # 결과 저장/로드 (JSON)
│   └── utils.py             # GPU 모니터링, 로깅
├── prompts/                 # 프롬프트 템플릿 (caption, keyword, summary)
├── tests/                   # 유닛 테스트
├── outputs/                 # 결과 JSON 저장
└── model_cache/             # HuggingFace 모델 캐시
```

## 테스트

```bash
python -m pytest tests/ -v
```

## 기술 스택

| 구분 | 기술 |
|------|------|
| 모델 | Qwen/Qwen3.5-2B (Gated DeltaNet + Sparse MoE) |
| 모델 클래스 | `Qwen3_5ForConditionalGeneration` |
| 프레임워크 | transformers (git main), PyTorch 2.4+ |
| 검색 | DuckDuckGo (`duckduckgo-search`) |
| UI | Gradio |
| 정밀도 | BFloat16 |

## VRAM 사용량

| 항목 | 사용량 |
|------|--------|
| 모델 로딩 (BF16) | ~4.12 GB |
| 추론 시 (KV 캐시 포함) | ~4.13 GB |
| **여유 (8GB 기준)** | **~3.62 GB** |
