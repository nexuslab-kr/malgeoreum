"""헬스체크. 배포 환경의 상태 확인용이라 버전 접두사 없이 `/health`로 노출합니다."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.config import AppEnv, Settings, get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    app_env: AppEnv
    llm_mode: Literal["live", "dry_run"]


@router.get("/health", response_model=HealthResponse)
def health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    return HealthResponse(
        app_env=settings.app_env,
        llm_mode="live" if settings.is_llm_configured else "dry_run",
    )
