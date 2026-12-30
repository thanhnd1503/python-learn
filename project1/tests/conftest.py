from collections.abc import AsyncIterator, Callable

import httpx
import pytest
from fastapi import FastAPI
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from dealer.config import Settings
from dealer.main import create_app


class TestEnv(BaseSettings):
    """Chỉ đọc TEST_DATABASE_URL, để test không bao giờ chạm vào DB dev."""

    __test__ = False  # báo pytest đây không phải class test
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    test_database_url: SecretStr


MakeSettings = Callable[..., Settings]


@pytest.fixture
def make_settings() -> MakeSettings:
    """Tạo Settings trỏ vào DB test; truyền thêm keyword để ghi đè từng trường."""

    def make(**overrides: object) -> Settings:
        # model_validate chỉ kiểm tra dict này, không đọc biến môi trường hay .env:
        # test không bị ảnh hưởng bởi cấu hình trên máy người chạy.
        return Settings.model_validate({"database_url": TestEnv().test_database_url, **overrides})

    return make


async def open_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    # ASGITransport không tự chạy lifespan, nên phải mở lifespan bằng tay:
    # không có bước này thì app.state.engine chưa được tạo.
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c,
    ):
        yield c


@pytest.fixture
async def client(make_settings: MakeSettings) -> AsyncIterator[httpx.AsyncClient]:
    async for c in open_client(create_app(make_settings())):
        yield c
