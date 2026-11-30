"""Application settings loaded from environment variables.

This module intentionally uses only the Python standard library so basic tests
can run before third-party dependencies are installed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from os import environ
from pathlib import Path

ENV_PREFIX = "ANDMTABOT_"


def _load_dotenv() -> None:
    """Load local .env values without replacing explicitly exported variables."""
    env_file = Path(".env")
    if not env_file.exists():
        return

    for line in env_file.read_text().splitlines():
        value = line.strip()
        if not value or value.startswith("#") or "=" not in value:
            continue
        name, raw_value = value.split("=", 1)
        name = name.removeprefix("export ").strip()
        if name and name not in environ:
            environ[name] = raw_value.strip().strip('"').strip("'")


_load_dotenv()


def _env(name: str, default: str) -> str:
    return environ.get(f"{ENV_PREFIX}{name}", default)


def _bool_env(name: str, default: bool) -> bool:
    raw_value = environ.get(f"{ENV_PREFIX}{name}")
    if raw_value is None:
        return default

    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int | None = None) -> int | None:
    raw_value = environ.get(f"{ENV_PREFIX}{name}")
    if raw_value is None or not raw_value.strip():
        return default
    return int(raw_value)


@dataclass(frozen=True)
class Settings:
    app_name: str = "AndmtaBot"
    environment: str = "local"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    api_base_url: str = "http://127.0.0.1:8000/api/v1"
    database_url: str = "postgresql+asyncpg://andmtabot:andmtabot@localhost:5432/andmtabot"
    auto_create_db: bool = True
    master_admin_telegram_id: int | None = None
    redis_url: str = "redis://localhost:6379/0"
    telegram_bot_token: str = ""
    bot_api_key: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            app_name=_env("APP_NAME", cls.app_name),
            environment=_env("ENVIRONMENT", cls.environment),
            debug=_bool_env("DEBUG", cls.debug),
            api_v1_prefix=_env("API_V1_PREFIX", cls.api_v1_prefix),
            api_base_url=_env("API_BASE_URL", cls.api_base_url),
            database_url=_env("DATABASE_URL", cls.database_url),
            auto_create_db=_bool_env("AUTO_CREATE_DB", cls.auto_create_db),
            master_admin_telegram_id=_int_env("MASTER_ADMIN_TELEGRAM_ID"),
            redis_url=_env("REDIS_URL", cls.redis_url),
            telegram_bot_token=_env("TELEGRAM_BOT_TOKEN", cls.telegram_bot_token),
            bot_api_key=_env("BOT_API_KEY", ""),
        )


def get_settings() -> Settings:
    return Settings.from_env()
