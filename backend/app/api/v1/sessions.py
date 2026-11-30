"""놀이 세션 API."""

from fastapi import APIRouter

from app.schemas.touch_log import SessionTouchLogUploadRequest, SessionTouchLogUploadResponse

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("/touch-logs/validate", response_model=SessionTouchLogUploadResponse)
def validate_touch_logs(
    payload: SessionTouchLogUploadRequest,
) -> SessionTouchLogUploadResponse:
    """터치 로그 일괄 업로드 본문을 검증합니다. 저장은 DB 연동 후에 추가합니다."""
    return SessionTouchLogUploadResponse(
        session_id=payload.session_id,
        accepted_count=len(payload.logs),
        correct_count=sum(log.is_correct for log in payload.logs),
    )
