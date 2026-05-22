from PIL import Image

from src.captioner import generate_caption
from src.keyword_extractor import extract_keywords
from src.searcher import search_web
from src.summarizer import summarize
from src.file_io import save_result
from src.utils import logger, log_gpu_usage

# 파이프라인 단계 식별자 (프론트엔드 진행 표시와 1:1 대응)
STEPS = ("caption", "keywords", "search", "summary")


def stream_pipeline(
    image: Image.Image | None = None,
    text: str | None = None,
    save: bool = True,
):
    """파이프라인을 단계별로 실행하며 진행 이벤트를 yield하는 동기 제너레이터.

    각 yield 사이에서 블로킹 작업(LLM generation, 웹 검색)이 수행되므로,
    호출 측에서 `next()`를 스레드풀로 위임하면 단계별 SSE 스트리밍이 가능하다.

    Yields:
        dict 이벤트. `type` 값:
        - step_start   : 해당 단계 시작 (step)
        - step_done    : 해당 단계 완료 (step, data)
        - step_skipped : 해당 단계 건너뜀 (step) — 예: 이미지 없음
        - step_error   : 해당 단계 실패 (step, message) — 파이프라인은 계속 진행
        - done         : 전체 완료 (result=최종 dict)
    """
    if image is None and not text:
        raise ValueError("이미지 또는 텍스트 중 하나는 반드시 입력해야 합니다.")

    result = {
        "caption": None,
        "keywords": None,
        "search_results": None,
        "summary": None,
        "error": None,
    }

    # 1단계: 캡셔닝 (이미지가 있을 때만)
    if image is not None:
        yield {"type": "step_start", "step": "caption"}
        try:
            logger.info("Step 1: Generating caption...")
            result["caption"] = generate_caption(image)
            log_gpu_usage("after_caption")
        except Exception as e:
            logger.error("Caption generation failed: %s", e)
            result["error"] = f"캡셔닝 실패: {e}"
            yield {"type": "step_error", "step": "caption", "message": str(e)}
        else:
            yield {"type": "step_done", "step": "caption", "data": result["caption"]}
    else:
        yield {"type": "step_skipped", "step": "caption"}

    # 캡션 또는 텍스트를 키워드 추출 입력으로 사용
    query_text = result["caption"] or text
    if text and result["caption"]:
        query_text = f"{text} {result['caption']}"

    # 캡셔닝이 실패했고 폴백할 텍스트도 없으면 진행 불가
    if not query_text:
        yield {"type": "done", "result": result}
        return

    # 2단계: 키워드 추출
    yield {"type": "step_start", "step": "keywords"}
    try:
        logger.info("Step 2: Extracting keywords...")
        result["keywords"] = extract_keywords(query_text)
    except Exception as e:
        logger.error("Keyword extraction failed: %s", e)
        result["error"] = f"키워드 추출 실패: {e}"
        # 폴백: 원본 텍스트로 검색
        result["keywords"] = [query_text[:50]]
    yield {"type": "step_done", "step": "keywords", "data": result["keywords"]}

    # 3단계: 웹 검색
    yield {"type": "step_start", "step": "search"}
    try:
        logger.info("Step 3: Searching web...")
        result["search_results"] = search_web(result["keywords"])
    except Exception as e:
        logger.error("Web search failed: %s", e)
        result["error"] = f"검색 실패: {e}"
        result["search_results"] = []
    yield {"type": "step_done", "step": "search", "data": result["search_results"]}

    # 4단계: 요약
    yield {"type": "step_start", "step": "summary"}
    try:
        logger.info("Step 4: Summarizing...")
        result["summary"] = summarize(query_text, result["search_results"])
        log_gpu_usage("after_summary")
    except Exception as e:
        logger.error("Summarization failed: %s", e)
        result["error"] = f"요약 실패: {e}"
        result["summary"] = "요약 생성에 실패했습니다."
    yield {"type": "step_done", "step": "summary", "data": result["summary"]}

    # 결과 저장
    if save:
        try:
            save_result(result)
        except Exception as e:
            logger.error("Failed to save result: %s", e)

    yield {"type": "done", "result": result}


def run_pipeline(
    image: Image.Image | None = None,
    text: str | None = None,
    save: bool = True,
) -> dict:
    """전체 파이프라인을 끝까지 실행하고 최종 결과 dict를 반환 (CLI/동기 호출용).

    내부적으로 stream_pipeline 제너레이터를 소비한다.

    Args:
        image: 입력 이미지 (선택)
        text: 입력 텍스트 (선택)
        save: 결과를 파일로 저장할지 여부

    Returns:
        각 단계 결과를 담은 dict
    """
    result = {
        "caption": None,
        "keywords": None,
        "search_results": None,
        "summary": None,
        "error": None,
    }
    for event in stream_pipeline(image=image, text=text, save=save):
        if event["type"] == "done":
            result = event["result"]
    return result
