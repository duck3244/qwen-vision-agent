import pytest
from unittest.mock import patch, MagicMock
from PIL import Image

from src.pipeline import run_pipeline


def test_pipeline_requires_input():
    """이미지와 텍스트 모두 없으면 에러."""
    with pytest.raises(ValueError, match="이미지 또는 텍스트"):
        run_pipeline(image=None, text=None, save=False)


def test_pipeline_text_only():
    """텍스트 전용 파이프라인 (모킹)."""
    with patch("src.pipeline.extract_keywords") as mock_kw, \
         patch("src.pipeline.search_web") as mock_search, \
         patch("src.pipeline.summarize") as mock_summarize:

        mock_kw.return_value = ["테스트", "키워드"]
        mock_search.return_value = [
            {"title": "결과", "url": "https://example.com", "snippet": "내용"}
        ]
        mock_summarize.return_value = "테스트 요약입니다."

        result = run_pipeline(text="테스트 질문", save=False)

        assert result["caption"] is None
        assert result["keywords"] == ["테스트", "키워드"]
        assert len(result["search_results"]) == 1
        assert result["summary"] == "테스트 요약입니다."
        assert result["error"] is None


def test_pipeline_image_input():
    """이미지 파이프라인 (모킹)."""
    img = Image.new("RGB", (100, 100), color="blue")

    with patch("src.pipeline.generate_caption") as mock_cap, \
         patch("src.pipeline.extract_keywords") as mock_kw, \
         patch("src.pipeline.search_web") as mock_search, \
         patch("src.pipeline.summarize") as mock_summarize:

        mock_cap.return_value = "파란색 이미지"
        mock_kw.return_value = ["파란색", "이미지"]
        mock_search.return_value = []
        mock_summarize.return_value = "요약 결과"

        result = run_pipeline(image=img, save=False)

        assert result["caption"] == "파란색 이미지"
        mock_cap.assert_called_once_with(img)


def test_pipeline_caption_failure_with_text_fallback():
    """캡셔닝 실패 시 텍스트로 폴백."""
    img = Image.new("RGB", (100, 100))

    with patch("src.pipeline.generate_caption") as mock_cap, \
         patch("src.pipeline.extract_keywords") as mock_kw, \
         patch("src.pipeline.search_web") as mock_search, \
         patch("src.pipeline.summarize") as mock_summarize:

        mock_cap.side_effect = RuntimeError("VRAM 부족")
        mock_kw.return_value = ["폴백"]
        mock_search.return_value = []
        mock_summarize.return_value = "폴백 요약"

        result = run_pipeline(image=img, text="폴백 텍스트", save=False)

        assert result["caption"] is None
        assert "캡셔닝 실패" in result["error"]
        # 텍스트 폴백으로 나머지 파이프라인 계속 진행
        assert result["keywords"] == ["폴백"]


def test_pipeline_search_failure():
    """검색 실패 시 빈 결과."""
    with patch("src.pipeline.extract_keywords") as mock_kw, \
         patch("src.pipeline.search_web") as mock_search, \
         patch("src.pipeline.summarize") as mock_summarize:

        mock_kw.return_value = ["키워드"]
        mock_search.side_effect = Exception("네트워크 에러")
        mock_summarize.return_value = "빈 요약"

        result = run_pipeline(text="테스트", save=False)

        assert result["search_results"] == []
        assert "검색 실패" in result["error"]
