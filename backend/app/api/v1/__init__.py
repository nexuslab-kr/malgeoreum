"""API v1 라우터 모음."""

from fastapi import APIRouter

from app.api.v1 import sessions, toys

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(toys.router)
api_router.include_router(sessions.router)
