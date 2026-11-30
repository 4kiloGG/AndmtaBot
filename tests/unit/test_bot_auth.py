"""Requests must come from the trusted bot before user IDs are accepted."""

from unittest.mock import patch

import httpx
import pytest

from app.bot.client import BackendClient
from app.config import Settings
from app.db.session import get_db
from app.main import create_app

TEST_KEY = "test-only-shared-key"


@pytest.mark.asyncio
@pytest.mark.parametrize("api_key", [None, "wrong-key"])
async def test_forged_identity_cannot_register_or_call_admin_routes(api_key: str | None) -> None:
    app = create_app(Settings(auto_create_db=False, bot_api_key=TEST_KEY))

    async def forbidden_db() -> None:
        raise AssertionError("Unauthenticated requests must not reach the database")

    app.dependency_overrides[get_db] = forbidden_db
    headers = {"X-Telegram-User-Id": "123456789"}
    if api_key is not None:
        headers["X-Bot-API-Key"] = api_key
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test", headers=headers
    ) as client:
        registration = await client.post(
            "/api/v1/users", json={"telegram_id": 123456789, "first_name": "Forged"}
        )
        admin = await client.post("/api/v1/admin/users/987654321/admin")
    assert registration.status_code == 401
    assert admin.status_code == 401


@pytest.mark.asyncio
async def test_missing_configuration_fails_closed_but_health_remains_available() -> None:
    app = create_app(Settings(auto_create_db=False, bot_api_key=""))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/status", headers={"X-Bot-API-Key": TEST_KEY})
        health = await client.get("/health")
    assert response.status_code == 503
    assert health.status_code == 200


@pytest.mark.asyncio
async def test_bot_client_sends_key_with_and_without_user_identity() -> None:
    app = create_app(Settings(auto_create_db=False, bot_api_key=TEST_KEY))
    requests: list[httpx.Request] = []

    async def capture(request: httpx.Request) -> None:
        requests.append(request)

    original_client = httpx.AsyncClient

    def make_client(
        *, base_url: str, timeout: float, headers: dict[str, str]
    ) -> httpx.AsyncClient:
        return original_client(
            base_url=base_url,
            timeout=timeout,
            headers=headers,
            transport=httpx.ASGITransport(app=app),
            event_hooks={"request": [capture]},
        )

    with patch("app.bot.client.httpx.AsyncClient", side_effect=make_client):
        backend = BackendClient("http://test/api/v1", TEST_KEY)
    try:
        # Registration omits user identity; later bot requests include it.
        # Exercise both header combinations against a route without database access.
        await backend._request("GET", "/status")
        result = await backend._request("GET", "/status", telegram_id=123456789)
    finally:
        await backend.close()
    assert result == {"status": "ok"}
    assert requests[0].headers["X-Bot-API-Key"] == TEST_KEY
    assert "X-Telegram-User-Id" not in requests[0].headers
    assert requests[1].headers["X-Bot-API-Key"] == TEST_KEY
    assert requests[1].headers["X-Telegram-User-Id"] == "123456789"


def test_bot_client_refuses_an_empty_key() -> None:
    with pytest.raises(ValueError, match="ANDMTABOT_BOT_API_KEY"):
        BackendClient("http://test/api/v1", "")
