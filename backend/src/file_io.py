import json
from datetime import datetime

import config
from src.utils import logger


def save_result(result: dict, filename: str | None = None) -> str:
    """파이프라인 결과를 JSON 파일로 저장."""
    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"result_{timestamp}.json"

    filepath = config.OUTPUTS_DIR / filename
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    logger.info("Result saved: %s", filepath)
    return str(filepath)


def load_result(filename: str) -> dict:
    """저장된 결과 파일 로드."""
    filepath = config.OUTPUTS_DIR / filename
    with open(filepath, encoding="utf-8") as f:
        return json.load(f)
