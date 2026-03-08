import torch
from transformers import AutoProcessor
from transformers.models.qwen3_5 import Qwen3_5ForConditionalGeneration

import config
from src.utils import logger, log_gpu_usage

_model = None
_processor = None


def load_model():
    """Qwen3.5-2B 모델과 프로세서를 로딩하고 캐싱."""
    global _model, _processor

    if _model is not None and _processor is not None:
        return _model, _processor

    logger.info("Loading model: %s", config.MODEL_ID)
    log_gpu_usage("before_load")

    config.MODEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    _processor = AutoProcessor.from_pretrained(
        config.MODEL_ID,
        cache_dir=str(config.MODEL_CACHE_DIR),
        trust_remote_code=True,
    )

    _model = Qwen3_5ForConditionalGeneration.from_pretrained(
        config.MODEL_ID,
        cache_dir=str(config.MODEL_CACHE_DIR),
        dtype=getattr(torch, config.TORCH_DTYPE),
        device_map=config.DEVICE_MAP,
        trust_remote_code=True,
    )

    log_gpu_usage("after_load")
    logger.info("Model loaded successfully")
    return _model, _processor


def get_model():
    """이미 로딩된 모델 반환. 없으면 로딩."""
    if _model is None:
        return load_model()
    return _model, _processor
