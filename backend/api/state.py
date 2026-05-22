"""API 전역 상태.

모델은 ~4GB로 로딩에 수십 초가 걸리므로 서버 기동을 막지 않도록
백그라운드에서 로딩한다. `ready` 플래그로 준비 여부를 노출한다.
GPU 8GB VRAM은 동시 추론을 견디지 못하므로 `gpu_lock`으로 직렬화한다.
"""
import asyncio


class AppState:
    def __init__(self) -> None:
        # 모델 로딩 완료 여부
        self.ready: bool = False
        # 로딩 실패 시 메시지 (성공이면 None)
        self.load_error: str | None = None
        # GPU 추론 직렬화 락 — 한 번에 한 요청만 파이프라인 실행
        self.gpu_lock: asyncio.Lock = asyncio.Lock()


# 프로세스 전역 단일 인스턴스
state = AppState()
