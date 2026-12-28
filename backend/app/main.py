"""FastAPI 애플리케이션 진입점. 실행: `uvicorn app.main:app`"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router, health
from app.core.config import get_settings

# 로컬에서 프로토타입 화면을 띄우는 주소
LOCAL_ORIGINS = ["http://127.0.0.1:5500", "http://localhost:5500"]


async def _validation_error_handler(_: Request, error: RequestValidationError) -> JSONResponse:
    """검증 실패 응답. 개인정보가 되돌아가지 않도록 입력값(input, ctx)은 싣지 않습니다."""
    details = [
        {"loc": list(item["loc"]), "type": item["type"], "msg": item["msg"]}
        for item in error.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "요청 형식이 올바르지 않습니다",
                "details": details,
            }
        },
    )


def create_app() -> FastAPI:
    app = FastAPI(title="말걸음 API", version="0.1.0")
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.include_router(health.router)
    app.include_router(api_router)
    if get_settings().app_env == "local":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=LOCAL_ORIGINS,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )
    return app


app = create_app()
