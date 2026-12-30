"""Kết nối PostgreSQL: tạo engine, kiểm tra kết nối."""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from dealer.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    """Tạo engine (kèm connection pool). Chưa mở kết nối nào: kết nối mở khi dùng lần đầu."""
    return create_async_engine(
        settings.database_url.get_secret_value(),
        echo=settings.debug,  # debug thì in mọi câu SQL ra log
        pool_pre_ping=True,  # kiểm tra kết nối trong pool còn sống trước khi dùng
    )


async def ping(engine: AsyncEngine, timeout: float) -> None:
    """Chạy SELECT 1. DB không trả lời trong `timeout` giây thì TimeoutError.

    Ném ra: TimeoutError, OSError (không kết nối được), sqlalchemy.exc.SQLAlchemyError.
    """
    async with asyncio.timeout(timeout), engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
