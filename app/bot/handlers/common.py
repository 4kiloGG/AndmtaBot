"""Shared Telegram handler helpers."""

from __future__ import annotations

from typing import Any, cast

from telegram import Update
from telegram.ext import ContextTypes

from app.bot.client import BackendClient, BackendError


def get_backend(context: ContextTypes.DEFAULT_TYPE) -> BackendClient:
    return cast(BackendClient, context.application.bot_data["backend"])


async def report_backend_error(update: Update, error: BackendError) -> None:
    message = update.effective_message
    if message is not None:
        await message.reply_text(f"I could not complete that request: {error}")


def user_details(update: Update) -> dict[str, Any]:
    user = update.effective_user
    if user is None:
        raise ValueError("Telegram user is missing")
    return {
        "telegram_id": user.id,
        "username": user.username,
        "first_name": user.first_name or "Friend",
    }
