from src.summarizer import _format_results, summarize


def test_format_results():
    results = [
        {"title": "제목1", "url": "https://a.com", "snippet": "내용1"},
        {"title": "제목2", "url": "https://b.com", "snippet": "내용2"},
    ]
    formatted = _format_results(results)
    assert "1. [제목1](https://a.com)" in formatted
    assert "2. [제목2](https://b.com)" in formatted
    assert "내용1" in formatted
    assert "내용2" in formatted


def test_summarize_empty_results():
    result = summarize("query", [])
    assert "검색 결과가 없어" in result
