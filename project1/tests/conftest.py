from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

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


# --- DB thật cho test model ----------------------------------------------------

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def test_db_url() -> str:
    return TestEnv().test_database_url.get_secret_value()


test_db_url.__test__ = False  # type: ignore[attr-defined]  # không phải hàm test


def alembic_config() -> Config:
    """Config của Alembic trỏ vào dealer_test (env.py đọc attributes["db_url"])."""
    cfg = Config(ALEMBIC_INI)
    cfg.attributes["db_url"] = test_db_url()
    cfg.attributes["configure_logger"] = False  # không để Alembic đè cấu hình log của pytest
    return cfg


@pytest.fixture(scope="session")
def migrated_db() -> Iterator[str]:
    """Chạy MỘT lần cho cả phiên test: xóa sạch rồi dựng schema bằng chính các migration.

    Fixture đồng bộ (không async) vì env.py tự gọi asyncio.run(): không được gọi nó
    khi đang có event loop chạy.
    """
    cfg = alembic_config()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield test_db_url()


@pytest.fixture
async def session(migrated_db: str) -> AsyncIterator[AsyncSession]:
    """Mỗi test một transaction, cuối test rollback: test sau luôn thấy DB trống.

    join_transaction_mode="create_savepoint": khi test gọi session.commit(), chỉ một
    SAVEPOINT được chốt; transaction bên ngoài vẫn rollback được.
    """
    engine = create_async_engine(migrated_db)
    async with engine.connect() as conn:
        outer = await conn.begin()
        s = AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            yield s
        finally:
            await s.close()
            await outer.rollback()
    await engine.dispose()
