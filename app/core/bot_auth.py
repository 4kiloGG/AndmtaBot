"""Authenticate the trusted Telegram bot before accepting user identity headers."""

from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyHeader

bot_api_key_header = APIKeyHeader(name="X-Bot-API-Key", auto_error=False)


async def require_bot_api_key(
    request: Request,
    api_key: Annotated[str | None, Depends(bot_api_key_header)],
) -> None:
    expected = request.app.state.settings.bot_api_key
    if not expected.strip():
        raise HTTPException(status_code=503, detail="Bot API authentication is not configured")
    if not api_key or not compare_digest(api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid bot API key")
