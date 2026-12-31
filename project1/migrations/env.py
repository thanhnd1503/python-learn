"""Alembic chạy file này mỗi lần gọi lệnh (upgrade, downgrade, revision --autogenerate).

URL lấy theo thứ tự:
1. config.attributes["db_url"]: test truyền vào để chạy trên dealer_test.
2. Settings().database_url: DATABASE_URL trong .env hoặc biến môi trường.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from dealer.config import get_settings
from dealer.models import Base

config = context.config

if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

# Autogenerate so Base.metadata (các model) với DB thật để sinh migration.
target_metadata = Base.metadata


def _db_url() -> str:
    url = config.attributes.get("db_url")
    if isinstance(url, str):
        return url
    return get_settings().database_url.get_secret_value()


def run_migrations_offline() -> None:
    """`alembic upgrade head --sql`: chỉ in SQL ra màn hình, không kết nối DB."""
    context.configure(
        url=_db_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    # compare_server_default: autogenerate phát hiện cả khi đổi DEFAULT của cột.
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    # NullPool: chạy migration xong là đóng kết nối, không giữ pool.
    engine = create_async_engine(_db_url(), poolclass=pool.NullPool)
    async with engine.connect() as connection:
        # Alembic viết đồng bộ; run_sync chạy nó trên kết nối async.
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_async_migrations())
