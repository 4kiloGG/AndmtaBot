"""Small HTTP client used by Telegram handlers to call the backend API."""

from __future__ import annotations

from typing import Any, cast

import httpx


class BackendError(RuntimeError):
    """Raised when the backend cannot complete a bot request."""


class BackendClient:
    def __init__(self, base_url: str) -> None:
        self._client = httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=10.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = await self._client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise BackendError("The backend is unavailable") from exc

        if response.is_error:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise BackendError(str(detail))
        return response.json()

    async def register_user(
        self, telegram_id: int, username: str | None, first_name: str
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                "/users",
                json={
                    "telegram_id": telegram_id,
                    "username": username,
                    "first_name": first_name,
                },
            ),
        )

    async def create_workbook(self, owner_telegram_id: int, title: str) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                "/workbooks",
                json={"owner_telegram_id": owner_telegram_id, "title": title},
            ),
        )

    async def list_workbooks(self, owner_telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request(
                "GET", "/workbooks", params={"owner_telegram_id": owner_telegram_id}
            ),
        )

    async def create_quiz(self, workbook_id: int, title: str) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request("POST", f"/workbooks/{workbook_id}/quizzes", json={"title": title}),
        )

    async def list_quizzes(self, workbook_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]], await self._request("GET", f"/workbooks/{workbook_id}/quizzes")
        )

    async def add_question(
        self, quiz_id: int, prompt: str, choices: list[str], correct_option: int
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/quizzes/{quiz_id}/questions",
                json={
                    "prompt": prompt,
                    "choices": choices,
                    "correct_option": correct_option,
                },
            ),
        )

    async def publish_quiz(self, quiz_id: int) -> dict[str, Any]:
        return cast(dict[str, Any], await self._request("POST", f"/quizzes/{quiz_id}/publish"))

    async def start_attempt(self, quiz_id: int, telegram_user_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/quizzes/{quiz_id}/attempts",
                json={"telegram_user_id": telegram_user_id},
            ),
        )

    async def list_questions(self, quiz_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]], await self._request("GET", f"/quizzes/{quiz_id}/questions")
        )

    async def save_answer(
        self, attempt_id: int, question_id: int, selected_option: int
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/attempts/{attempt_id}/answers/{question_id}",
                json={"selected_option": selected_option},
            ),
        )

    async def submit_attempt(self, attempt_id: int) -> dict[str, Any]:
        return cast(dict[str, Any], await self._request("POST", f"/attempts/{attempt_id}/submit"))
