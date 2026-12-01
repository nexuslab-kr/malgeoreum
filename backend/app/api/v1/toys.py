"""교구 API."""

from typing import Annotated

from fastapi import APIRouter, Body, Request

from app.core.guardrails import find_commercial_characters
from app.schemas.toy import ToyConfig, ToyValidationResponse

router = APIRouter(prefix="/toys", tags=["toys"])


@router.post("/validate", response_model=ToyValidationResponse)
async def validate_toy(
    config: Annotated[ToyConfig, Body()], request: Request
) -> ToyValidationResponse:
    """교구 JSON을 검증하고 치환이 끝난 설정을 돌려줍니다."""
    # 검증된 설정은 이미 치환됐으므로, 어떤 키워드를 바꿨는지는 원본 본문에서 찾습니다.
    original = await request.json()
    return ToyValidationResponse(
        template_type=config.template_type,
        difficulty=config.difficulty,
        config=config,
        substituted_keywords=find_commercial_characters(original),
    )
