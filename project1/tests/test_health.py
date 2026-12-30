import httpx
import pytest
from pydantic import SecretStr

from dealer.main import create_app
from tests.conftest import MakeSettings, open_client


async def test_health_ok_when_db_is_up(client: httpx.AsyncClient) -> None:
    r = await client.get("/health")
    assert r.status_code == 200, "DB test chưa chạy? Chạy: docker compose up -d"
    assert r.json() == {"status": "ok", "database": "ok"}


async def get_health(settings_overrides: dict[str, object], make: MakeSettings) -> httpx.Response:
    async for c in open_client(create_app(make(**settings_overrides))):
        return await c.get("/health")
    raise AssertionError("không mở được client")


async def test_health_503_when_db_refuses_connection(
    make_settings: MakeSettings, caplog: pytest.LogCaptureFixture
) -> None:
    # Cổng 1 không có gì lắng nghe: bị từ chối kết nối ngay lập tức.
    url = SecretStr("postgresql+asyncpg://dealer:dealer@127.0.0.1:1/dealer")
    r = await get_health({"database_url": url}, make_settings)
    assert r.status_code == 503
    assert r.json() == {"status": "degraded", "database": "unavailable"}
    assert "DB không dùng được" in caplog.text
    assert "127.0.0.1" not in r.text  # chi tiết lỗi chỉ nằm trong log


async def test_health_503_when_db_too_slow(make_settings: MakeSettings) -> None:
    # Timeout 0: hết giờ ngay ở lần đầu phải chờ mạng, luôn ra TimeoutError.
    r = await get_health({"db_connect_timeout": 0}, make_settings)
    assert r.status_code == 503


async def test_app_starts_even_when_db_is_down(make_settings: MakeSettings) -> None:
    # Engine tạo lười: khởi động không kết nối DB, nên app vẫn lên và /health báo 503.
    url = SecretStr("postgresql+asyncpg://dealer:dealer@127.0.0.1:1/dealer")
    app = create_app(make_settings(database_url=url))
    async with app.router.lifespan_context(app):
        assert app.state.engine is not None


async def test_version_returns_app_name_and_debug(make_settings: MakeSettings) -> None:
    app = create_app(make_settings(app_name="Dealer Test", debug=True))
    async for c in open_client(app):
        r = await c.get("/version")
        assert r.status_code == 200
        assert r.json() == {"app": "Dealer Test", "debug": True}
