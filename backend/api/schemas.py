"""API 응답 Pydantic 스키마."""
from pydantic import BaseModel


class GpuInfo(BaseModel):
    available: bool
    device: str | None = None
    allocated_gb: float | None = None
    reserved_gb: float | None = None
    total_gb: float | None = None
    free_gb: float | None = None


class StatusResponse(BaseModel):
    ready: bool
    load_error: str | None = None
    gpu: GpuInfo


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str


class AnalyzeResult(BaseModel):
    """파이프라인 최종 결과 (SSE `done` 이벤트의 payload)."""
    caption: str | None = None
    keywords: list[str] | None = None
    search_results: list[SearchResult] | None = None
    summary: str | None = None
    error: str | None = None
