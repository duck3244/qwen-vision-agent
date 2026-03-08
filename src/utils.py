import logging
import torch

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("qwen-vision-agent")


def get_gpu_info() -> dict:
    """현재 GPU 메모리 사용량 반환."""
    if not torch.cuda.is_available():
        return {"available": False}
    allocated = torch.cuda.memory_allocated() / 1024**3
    reserved = torch.cuda.memory_reserved() / 1024**3
    total = torch.cuda.get_device_properties(0).total_memory / 1024**3
    return {
        "available": True,
        "device": torch.cuda.get_device_name(0),
        "allocated_gb": round(allocated, 2),
        "reserved_gb": round(reserved, 2),
        "total_gb": round(total, 2),
        "free_gb": round(total - allocated, 2),
    }


def log_gpu_usage(tag: str = "") -> None:
    """GPU 메모리 사용량을 로그에 출력."""
    info = get_gpu_info()
    if not info["available"]:
        logger.warning("CUDA not available")
        return
    prefix = f"[{tag}] " if tag else ""
    logger.info(
        "%sGPU %s — allocated: %.2f GB / total: %.2f GB (free: %.2f GB)",
        prefix,
        info["device"],
        info["allocated_gb"],
        info["total_gb"],
        info["free_gb"],
    )
