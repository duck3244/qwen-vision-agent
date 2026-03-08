import time

from duckduckgo_search import DDGS

import config
from src.utils import logger

_cache: dict[str, list[dict]] = {}


def search_web(keywords: list[str]) -> list[dict]:
    """DuckDuckGo로 키워드 검색. 결과를 인메모리 캐싱."""
    query = " ".join(keywords)

    if query in _cache:
        logger.info("Search cache hit: %s", query)
        return _cache[query]

    logger.info("Searching DuckDuckGo: %s", query)
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=config.SEARCH_MAX_RESULTS))
    except Exception as e:
        logger.error("Search failed: %s", e)
        return []

    # title, href, body 형태로 정규화
    normalized = []
    for r in results:
        normalized.append({
            "title": r.get("title", ""),
            "url": r.get("href", ""),
            "snippet": r.get("body", ""),
        })

    _cache[query] = normalized
    logger.info("Search returned %d results", len(normalized))

    time.sleep(config.SEARCH_DELAY_SEC)
    return normalized
