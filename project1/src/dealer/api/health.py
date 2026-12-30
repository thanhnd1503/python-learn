"""GET /health: cho load balancer và docker biết app còn sống và DB có dùng được không."""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from dealer.config import Settings, get_settings
from dealer.db import ping

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable"]


class VersionOut(BaseModel):
    app: str
    debug: bool


def get_engine(request: Request) -> AsyncEngine:
    """Lấy engine đã tạo lúc khởi động (lưu trong app.state)."""
    engine: AsyncEngine = request.app.state.engine
    return engine


@router.get("/health", response_model=HealthOut)
async def health(
    response: Response,
    engine: Annotated[AsyncEngine, Depends(get_engine)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthOut:
    try:
        await ping(engine, settings.db_connect_timeout)
    except (TimeoutError, OSError, SQLAlchemyError) as exc:
        # Ghi lỗi chi tiết vào log, không trả ra ngoài (có thể lộ host, user DB).
        logger.warning("health: DB không dùng được: %r", exc)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthOut(status="degraded", database="unavailable")
    return HealthOut(status="ok", database="ok")


@router.get("/version")
async def version(
    settings: Annotated[Settings, Depends(get_settings)],
) -> VersionOut:
    return VersionOut(app=settings.app_name, debug=settings.debug)
