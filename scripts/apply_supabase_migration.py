"""Apply the checked-in PostgreSQL schema to the configured Supabase database."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import create_async_engine

MIGRATION = (
    Path(__file__).parents[1] / "supabase" / "migrations" / "20260920000000_initial_schema.sql"
)


async def apply_migration() -> None:
    database_url = os.environ.get("ANDMTABOT_DATABASE_URL", "")
    if not database_url.startswith("postgresql+asyncpg://"):
        raise RuntimeError("ANDMTABOT_DATABASE_URL must be a PostgreSQL asyncpg connection string")

    parsed = urlparse(database_url)
    print(f"Applying schema to PostgreSQL host: {parsed.hostname or '<unknown>'}")
    engine = create_async_engine(database_url, connect_args={"ssl": "require"})
    try:
        async with engine.begin() as connection:
            await connection.exec_driver_sql(MIGRATION.read_text())
    finally:
        await engine.dispose()
    print("Supabase schema migration applied.")


if __name__ == "__main__":
    asyncio.run(apply_migration())
