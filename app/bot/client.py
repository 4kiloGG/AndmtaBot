"""Small HTTP client used by Telegram handlers to call the backend API."""

from __future__ import annotations

from typing import Any, cast

import httpx


class BackendError(RuntimeError):
    """Raised when the backend cannot complete a bot request."""


class BackendClient:
    def __init__(self, base_url: str, api_key: str) -> None:
        if not api_key.strip():
            raise ValueError("ANDMTABOT_BOT_API_KEY is required to call the API")
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=10.0,
            headers={"X-Bot-API-Key": api_key},
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def _request(
        self, method: str, path: str, telegram_id: int | None = None, **kwargs: Any
    ) -> Any:
        headers = dict(kwargs.pop("headers", {}))
        if telegram_id is not None:
            headers["X-Telegram-User-Id"] = str(telegram_id)
        try:
            response = await self._client.request(method, path, headers=headers, **kwargs)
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

    async def get_commands(self, telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request("GET", f"/users/{telegram_id}/commands", telegram_id=telegram_id),
        )

    async def create_workbook(self, owner_telegram_id: int, title: str) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                "/workbooks",
                telegram_id=owner_telegram_id,
                json={"owner_telegram_id": owner_telegram_id, "title": title},
            ),
        )

    async def list_workbooks(self, owner_telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request(
                "GET",
                "/workbooks",
                telegram_id=owner_telegram_id,
                params={"owner_telegram_id": owner_telegram_id},
            ),
        )

    async def create_quiz(
        self, workbook_id: int, title: str, telegram_id: int, time_limit_seconds: int = 45
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/workbooks/{workbook_id}/quizzes",
                telegram_id=telegram_id,
                json={"title": title, "time_limit_seconds": time_limit_seconds},
            ),
        )

    async def get_quiz(self, quiz_id: int, telegram_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request("GET", f"/quizzes/{quiz_id}", telegram_id=telegram_id),
        )

    async def update_quiz_time(
        self, quiz_id: int, time_limit_seconds: int | None, telegram_id: int
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "PATCH",
                f"/quizzes/{quiz_id}/time-limit",
                telegram_id=telegram_id,
                json={"time_limit_seconds": time_limit_seconds},
            ),
        )

    async def list_quizzes(self, workbook_id: int, telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request(
                "GET", f"/workbooks/{workbook_id}/quizzes", telegram_id=telegram_id
            ),
        )

    async def list_available_quizzes(self, telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request("GET", "/quizzes", telegram_id=telegram_id),
        )

    async def add_question(
        self,
        quiz_id: int,
        prompt: str,
        choices: list[str],
        correct_option: int,
        telegram_id: int,
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/quizzes/{quiz_id}/questions",
                telegram_id=telegram_id,
                json={
                    "prompt": prompt,
                    "choices": choices,
                    "correct_option": correct_option,
                },
            ),
        )

    async def add_questions_bulk(
        self, quiz_id: int, questions: list[dict[str, Any]], telegram_id: int
    ) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request(
                "POST",
                f"/quizzes/{quiz_id}/questions/bulk",
                telegram_id=telegram_id,
                json={"questions": questions},
            ),
        )

    async def submit_quiz(self, quiz_id: int, telegram_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST", f"/quizzes/{quiz_id}/submit-approval", telegram_id=telegram_id
            ),
        )

    async def approve_quiz(self, quiz_id: int, telegram_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request("POST", f"/quizzes/{quiz_id}/approve", telegram_id=telegram_id),
        )

    async def start_attempt(self, quiz_id: int, telegram_user_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/quizzes/{quiz_id}/attempts",
                telegram_id=telegram_user_id,
                json={"telegram_user_id": telegram_user_id},
            ),
        )

    async def list_questions(self, quiz_id: int, telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request("GET", f"/quizzes/{quiz_id}/questions", telegram_id=telegram_id),
        )

    async def save_answer(
        self, attempt_id: int, question_id: int, selected_option: int, telegram_id: int
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/attempts/{attempt_id}/answers/{question_id}",
                telegram_id=telegram_id,
                json={"selected_option": selected_option},
            ),
        )

    async def submit_attempt(self, attempt_id: int, telegram_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request("POST", f"/attempts/{attempt_id}/submit", telegram_id=telegram_id),
        )

    async def list_admin_users(self, telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request("GET", "/admin/users", telegram_id=telegram_id),
        )

    async def grant_admin(self, target_telegram_id: int, actor_telegram_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/admin/users/{target_telegram_id}/admin",
                telegram_id=actor_telegram_id,
            ),
        )

    async def revoke_admin(self, target_telegram_id: int, actor_telegram_id: int) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "DELETE",
                f"/admin/users/{target_telegram_id}/admin",
                telegram_id=actor_telegram_id,
            ),
        )

    async def list_members(self, workbook_id: int, telegram_id: int) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            await self._request(
                "GET", f"/workbooks/{workbook_id}/members", telegram_id=telegram_id
            ),
        )

    async def grant_member(
        self, workbook_id: int, target_telegram_id: int, role: str, actor_telegram_id: int
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            await self._request(
                "POST",
                f"/workbooks/{workbook_id}/members",
                telegram_id=actor_telegram_id,
                json={"telegram_id": target_telegram_id, "role": role},
            ),
        )

    async def revoke_member(
        self, workbook_id: int, target_telegram_id: int, actor_telegram_id: int
    ) -> None:
        await self._request(
            "DELETE",
            f"/workbooks/{workbook_id}/members/{target_telegram_id}",
            telegram_id=actor_telegram_id,
        )
