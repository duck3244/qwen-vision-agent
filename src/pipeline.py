from PIL import Image

from src.captioner import generate_caption
from src.keyword_extractor import extract_keywords
from src.searcher import search_web
from src.summarizer import summarize
from src.file_io import save_result
from src.utils import logger, log_gpu_usage


def run_pipeline(
    image: Image.Image | None = None,
    text: str | None = None,
    save: bool = True,
) -> dict:
    """전체 파이프라인 실행.

    Args:
        image: 입력 이미지 (선택)
        text: 입력 텍스트 (선택)
        save: 결과를 파일로 저장할지 여부

    Returns:
        각 단계 결과를 담은 dict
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
        try:
            logger.info("Step 1: Generating caption...")
            result["caption"] = generate_caption(image)
            log_gpu_usage("after_caption")
        except Exception as e:
            logger.error("Caption generation failed: %s", e)
            result["error"] = f"캡셔닝 실패: {e}"
            if not text:
                return result

    # 캡션 또는 텍스트를 키워드 추출 입력으로 사용
    query_text = result["caption"] or text
    if text and result["caption"]:
        query_text = f"{text} {result['caption']}"

    # 2단계: 키워드 추출
    try:
        logger.info("Step 2: Extracting keywords...")
        result["keywords"] = extract_keywords(query_text)
    except Exception as e:
        logger.error("Keyword extraction failed: %s", e)
        result["error"] = f"키워드 추출 실패: {e}"
        # 폴백: 원본 텍스트로 검색
        result["keywords"] = [query_text[:50]]

    # 3단계: 웹 검색
    try:
        logger.info("Step 3: Searching web...")
        result["search_results"] = search_web(result["keywords"])
    except Exception as e:
        logger.error("Web search failed: %s", e)
        result["error"] = f"검색 실패: {e}"
        result["search_results"] = []

    # 4단계: 요약
    try:
        logger.info("Step 4: Summarizing...")
        result["summary"] = summarize(query_text, result["search_results"])
        log_gpu_usage("after_summary")
    except Exception as e:
        logger.error("Summarization failed: %s", e)
        result["error"] = f"요약 실패: {e}"
        result["summary"] = "요약 생성에 실패했습니다."

    # 결과 저장
    if save:
        try:
            save_result(result)
        except Exception as e:
            logger.error("Failed to save result: %s", e)

    return result
