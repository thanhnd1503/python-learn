"""Tạo app FastAPI.

Chạy dev (trong thư mục project1): uv run uvicorn dealer.main:create_app --factory --reload
--factory: uvicorn tự gọi create_app(), nên import module này không đọc cấu hình.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from dealer.api import health
from dealer.config import Settings, get_settings
from dealer.db import create_engine, create_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    """Lắp app từ cấu hình. Test truyền Settings riêng vào, không cần sửa biến môi trường."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        # Trước yield: chạy một lần lúc khởi động. Sau yield: lúc tắt.
        app.state.engine = create_engine(settings)
        app.state.session_factory = create_session_factory(app.state.engine)
        try:
            yield
        finally:
            await app.state.engine.dispose()  # đóng mọi kết nối trong pool

    app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
    # Mọi chỗ Depends(get_settings) trong app đều nhận đúng settings này.
    app.dependency_overrides[get_settings] = lambda: settings
    app.include_router(health.router)
    return app
