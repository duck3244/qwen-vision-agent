"""FastAPI 진입점.

실행 (backend/ 디렉터리에서):
    uvicorn api.main:app --host 0.0.0.0 --port 8000

dev에서 `--reload`는 권장하지 않음 — 코드 수정마다 ~4GB 모델을 재로딩함.
"""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
from src.model_loader import load_model
from src.utils import logger
from api.routes import router
from api.state import state


@asynccontextmanager
async def lifespan(app: FastAPI):
    """모델을 백그라운드 스레드에서 로딩 — 서버는 즉시 요청을 받을 수 있다.

    프론트엔드는 로딩 중 `/api/status`를 폴링하여 준비 여부를 확인한다.
    """
    async def _load() -> None:
        loop = asyncio.get_running_loop()
        try:
            logger.info("Loading model in background...")
            await loop.run_in_executor(None, load_model)
            state.ready = True
            logger.info("Model ready — API can serve /api/analyze.")
        except Exception as e:  # noqa: BLE001 — 어떤 실패든 상태에 기록
            state.load_error = str(e)
            logger.error("Model load failed: %s", e)

    task = asyncio.create_task(_load())
    yield
    if not task.done():
        task.cancel()


app = FastAPI(title="Qwen Vision Agent API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/health")
async def health() -> dict:
    """프로세스 생존 확인 (모델 준비 여부와 무관)."""
    return {"status": "ok"}
