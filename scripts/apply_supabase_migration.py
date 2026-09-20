"""Apply the checked-in PostgreSQL schema to the configured Supabase database."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from urllib.parse import urlparse

import asyncpg  # type: ignore[import-untyped]

MIGRATION = (
    Path(__file__).parents[1] / "supabase" / "migrations" / "20260920000000_initial_schema.sql"
)


def _database_url() -> str:
    value = os.environ.get("ANDMTABOT_DATABASE_URL", "")
    if value:
        return value

    env_file = Path(__file__).parents[1] / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("ANDMTABOT_DATABASE_URL="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


async def apply_migration() -> None:
    database_url = _database_url()
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if not database_url.startswith("postgresql+asyncpg://"):
        raise RuntimeError("ANDMTABOT_DATABASE_URL must be a PostgreSQL connection string")

    parsed = urlparse(database_url)
    print(f"Applying schema to PostgreSQL host: {parsed.hostname or '<unknown>'}")
    asyncpg_url = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    connection = await asyncpg.connect(asyncpg_url, ssl="require", statement_cache_size=0)
    try:
        async with connection.transaction():
            await connection.execute(MIGRATION.read_text())
    finally:
        await connection.close()
    print("Supabase schema migration applied.")


if __name__ == "__main__":
    asyncio.run(apply_migration())
