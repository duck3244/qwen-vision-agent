from unittest.mock import patch, MagicMock

import config
from src import searcher
from src.searcher import search_web


def test_search_web_returns_list():
    """실제 DuckDuckGo 검색 (네트워크 필요)."""
    results = search_web(["Python programming"])
    assert isinstance(results, list)
    if results:
        assert "title" in results[0]
        assert "url" in results[0]
        assert "snippet" in results[0]


def test_search_web_cache():
    """동일 쿼리 캐시 확인."""
    searcher._cache.clear()
    results1 = search_web(["test cache query"])
    results2 = search_web(["test cache query"])
    # 캐시 히트이므로 동일 객체
    assert results1 is results2


def test_search_web_error_handling():
    """검색 실패 시 빈 리스트 반환."""
    with patch("src.searcher.DDGS") as mock_ddgs:
        mock_ddgs.return_value.__enter__ = MagicMock(side_effect=Exception("Network error"))
        # 캐시에 없는 새 쿼리
        searcher._cache.pop("error test query", None)
        results = search_web(["error", "test", "query"])
        assert results == []


def test_search_web_normalizes_results():
    """검색 결과 정규화 확인."""
    mock_results = [
        {"title": "Title1", "href": "https://example.com", "body": "Snippet1"},
        {"title": "Title2", "href": "https://example2.com", "body": "Snippet2"},
    ]
    with patch("src.searcher.DDGS") as mock_ddgs:
        mock_instance = MagicMock()
        mock_instance.text.return_value = mock_results
        mock_ddgs.return_value.__enter__ = MagicMock(return_value=mock_instance)
        mock_ddgs.return_value.__exit__ = MagicMock(return_value=False)

        searcher._cache.pop("normalize test", None)
        results = search_web(["normalize", "test"])
        assert len(results) == 2
        assert results[0]["title"] == "Title1"
        assert results[0]["url"] == "https://example.com"
        assert results[0]["snippet"] == "Snippet1"
