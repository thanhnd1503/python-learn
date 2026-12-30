"""Cấu hình đọc từ biến môi trường và file .env, kiểm tra kiểu lúc khởi động."""

from functools import lru_cache

from pydantic import PostgresDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Biến môi trường có ưu tiên cao hơn file .env. Tên không phân biệt hoa thường."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_name: str = "Dealer API"
    debug: bool = False
    # SecretStr: in ra log hay repr chỉ thấy '**********', không lộ mật khẩu.
    database_url: SecretStr
    db_connect_timeout: float = 2.0  # giây

    @field_validator("database_url")
    @classmethod
    def _must_be_asyncpg(cls, value: SecretStr) -> SecretStr:
        # PostgresDsn kiểm tra cú pháp URL; ta chỉ chấp nhận driver async.
        url = PostgresDsn(value.get_secret_value())
        if url.scheme != "postgresql+asyncpg":
            raise ValueError(f"cần scheme postgresql+asyncpg, nhận được {url.scheme}")
        return value


@lru_cache
def get_settings() -> Settings:
    """Đọc cấu hình một lần, các lần sau trả lại cùng object."""
    return Settings()  # database_url lấy từ môi trường
