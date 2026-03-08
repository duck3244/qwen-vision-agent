import re

import torch

import config
from src.model_loader import get_model
from src.utils import logger


def _load_prompt() -> str:
    prompt_file = config.PROMPTS_DIR / "keyword.txt"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8").strip()
    return "Extract 3 to 5 search keywords from the following text. Return ONLY the keywords separated by commas.\n\nText: {text}"


def _extract_with_regex(text: str) -> list[str]:
    """LLM 추출 실패 시 regex 폴백: 명사구 추출."""
    en_words = re.findall(r"\b[A-Z][a-z]{1,}\b", text)
    ko_words = re.findall(r"[가-힣]{2,}", text)
    candidates = list(dict.fromkeys(en_words + ko_words))
    return candidates[:5]


def extract_keywords(text: str) -> list[str]:
    """텍스트에서 검색용 키워드를 추출."""
    model, processor = get_model()
    prompt_template = _load_prompt()
    prompt_text = prompt_template.format(text=text)

    messages = [{"role": "user", "content": prompt_text}]

    chat_text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True,
    )
    inputs = processor(text=chat_text, return_tensors="pt").to(model.device)

    with torch.no_grad():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=config.KEYWORD_MAX_TOKENS,
        )

    input_len = inputs["input_ids"].shape[-1]
    raw = processor.decode(output_ids[0][input_len:], skip_special_tokens=True).strip()

    # 쉼표 구분 파싱
    keywords = [kw.strip() for kw in raw.split(",") if kw.strip()]

    # 유효성 검사: 키워드가 1~5개이고 각각 50자 이하
    if 1 <= len(keywords) <= 5 and all(len(kw) < 50 for kw in keywords):
        logger.info("Keywords (LLM): %s", keywords)
        return keywords

    # 폴백
    logger.warning("LLM keyword extraction failed, using regex fallback. Raw: %s", raw[:100])
    fallback = _extract_with_regex(text)
    if fallback:
        logger.info("Keywords (regex): %s", fallback)
        return fallback

    # 최종 폴백: 원본 텍스트 앞부분
    logger.warning("Regex fallback also empty, using raw text")
    return [text[:50]]
