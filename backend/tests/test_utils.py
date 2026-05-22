import torch
from src.utils import get_gpu_info, log_gpu_usage


def test_get_gpu_info_returns_dict():
    info = get_gpu_info()
    assert isinstance(info, dict)
    assert "available" in info


def test_get_gpu_info_cuda_fields():
    info = get_gpu_info()
    if not info["available"]:
        return
    assert "device" in info
    assert "allocated_gb" in info
    assert "total_gb" in info
    assert "free_gb" in info
    assert info["total_gb"] > 0


def test_log_gpu_usage_no_error():
    # 에러 없이 실행되는지 확인
    log_gpu_usage("test")
    log_gpu_usage()
