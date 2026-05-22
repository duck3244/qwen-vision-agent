import json
import os
import config
from src.file_io import save_result, load_result


def test_save_and_load_result(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUTS_DIR", tmp_path)

    data = {
        "caption": "테스트 캡션",
        "keywords": ["키워드1", "키워드2"],
        "search_results": [{"title": "t", "url": "u", "snippet": "s"}],
        "summary": "테스트 요약",
        "error": None,
    }

    filepath = save_result(data, filename="test_output.json")
    assert os.path.exists(filepath)

    loaded = load_result("test_output.json")
    assert loaded["caption"] == "테스트 캡션"
    assert loaded["keywords"] == ["키워드1", "키워드2"]
    assert loaded["summary"] == "테스트 요약"
    assert loaded["error"] is None


def test_save_result_auto_filename(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUTS_DIR", tmp_path)

    filepath = save_result({"test": True})
    assert os.path.exists(filepath)
    assert filepath.endswith(".json")

    with open(filepath, encoding="utf-8") as f:
        data = json.load(f)
    assert data["test"] is True
