import pytest
from pydantic import SecretStr, ValidationError

from dealer.config import Settings


def test_missing_database_url_fails_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://dealer:dealer@localhost/dealer",  # driver đồng bộ
        "mysql+aiomysql://dealer:dealer@localhost/dealer",
        "không phải url",
    ],
)
def test_rejects_non_asyncpg_url(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url=SecretStr(url))


def test_password_is_hidden_in_repr() -> None:
    settings = Settings(
        _env_file=None, database_url=SecretStr("postgresql+asyncpg://u:matkhau@localhost/db")
    )
    assert "matkhau" not in repr(settings)
    assert "matkhau" in settings.database_url.get_secret_value()


def test_env_var_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEBUG", "true")
    settings = Settings(
        _env_file=None, database_url=SecretStr("postgresql+asyncpg://u:p@localhost/db")
    )
    assert settings.debug is True
