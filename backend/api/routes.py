"""API 라우트 — 상태 조회 및 SSE 분석 스트리밍."""
import asyncio
import io
import json

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sse_starlette.sse import EventSourceResponse

import config
from src.pipeline import stream_pipeline
from src.utils import get_gpu_info, logger
from api.schemas import GpuInfo, StatusResponse
from api.state import state

router = APIRouter()


@router.get("/status", response_model=StatusResponse)
async def get_status() -> StatusResponse:
    """모델 준비 여부와 GPU 메모리 상태를 반환.

    프론트엔드는 기동 직후 `ready=false` 동안 이 엔드포인트를 폴링한다.
    """
    return StatusResponse(
        ready=state.ready,
        load_error=state.load_error,
        gpu=GpuInfo(**get_gpu_info()),
    )


async def _decode_image(image: UploadFile) -> Image.Image:
    """업로드 파일을 검증하고 RGB PIL 이미지로 디코딩."""
    if image.content_type not in config.ALLOWED_IMAGE_TYPES:
        raise HTTPException(400, f"지원하지 않는 이미지 형식입니다: {image.content_type}")
    raw = await image.read()
    if len(raw) > config.MAX_UPLOAD_BYTES:
        limit_mb = config.MAX_UPLOAD_BYTES // (1024 * 1024)
        raise HTTPException(413, f"이미지가 너무 큽니다 (최대 {limit_mb}MB).")
    try:
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except (UnidentifiedImageError, OSError) as e:
        raise HTTPException(400, "이미지를 읽을 수 없습니다.") from e


def _sse(event: dict) -> dict:
    """파이프라인 이벤트를 sse-starlette 형식(event/data)으로 변환."""
    return {"event": event["type"], "data": json.dumps(event, ensure_ascii=False)}


async def _event_stream(pil_image: Image.Image | None, text: str | None):
    """stream_pipeline 제너레이터를 단계별로 구동하며 SSE 이벤트를 yield.

    동기 블로킹 단계(LLM generation, 웹 검색)는 스레드풀에서 실행하고,
    GPU 락으로 한 번에 한 분석만 수행되도록 직렬화한다.
    """
    loop = asyncio.get_running_loop()
    if state.gpu_lock.locked():
        yield _sse({"type": "queued", "message": "다른 분석이 진행 중입니다. 대기합니다..."})

    async with state.gpu_lock:
        gen = stream_pipeline(pil_image, text, save=True)
        try:
            while True:
                # 동기 제너레이터의 다음 단계를 스레드풀에서 실행 → 이벤트 루프 비차단
                event = await loop.run_in_executor(None, next, gen, None)
                if event is None:
                    break
                yield _sse(event)
        except asyncio.CancelledError:
            # 클라이언트 연결 종료 — 제너레이터를 닫고 조용히 종료
            gen.close()
            raise
        except Exception as e:  # noqa: BLE001
            logger.exception("Analyze stream failed")
            yield _sse({"type": "fatal", "message": str(e)})


@router.post("/analyze")
async def analyze(
    image: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
):
    """이미지/텍스트를 분석하고 진행 상황을 SSE로 스트리밍.

    SSE 이벤트: step_start / step_done / step_skipped / step_error / done / queued / fatal
    """
    if not state.ready:
        detail = state.load_error or "모델을 로딩 중입니다. 잠시 후 다시 시도하세요."
        raise HTTPException(503, detail)

    text = (text or "").strip() or None

    pil_image: Image.Image | None = None
    if image is not None and image.filename:
        pil_image = await _decode_image(image)

    if pil_image is None and not text:
        raise HTTPException(400, "이미지 또는 텍스트를 입력하세요.")

    return EventSourceResponse(_event_stream(pil_image, text))
