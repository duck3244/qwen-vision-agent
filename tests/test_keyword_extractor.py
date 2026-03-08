from src.keyword_extractor import _extract_with_regex


def test_regex_extracts_english_words():
    text = "The Eiffel Tower in Paris is a famous landmark"
    keywords = _extract_with_regex(text)
    assert len(keywords) > 0
    assert all(isinstance(kw, str) for kw in keywords)
    # 대문자로 시작하는 단어를 추출
    assert "Eiffel" in keywords
    assert "Tower" in keywords
    assert "Paris" in keywords


def test_regex_extracts_korean_words():
    text = "서울의 남산타워는 유명한 관광지입니다"
    keywords = _extract_with_regex(text)
    assert len(keywords) > 0
    assert any("서울" in kw or "남산타워" in kw or "관광지" in kw for kw in keywords)


def test_regex_mixed_language():
    text = "Seoul Tower에서 바라본 풍경은 Beautiful하다"
    keywords = _extract_with_regex(text)
    assert len(keywords) > 0
    assert len(keywords) <= 5


def test_regex_empty_text():
    keywords = _extract_with_regex("")
    assert keywords == []


def test_regex_no_match():
    text = "abc 123 def"
    keywords = _extract_with_regex(text)
    assert isinstance(keywords, list)
