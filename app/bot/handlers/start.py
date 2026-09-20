"""Telegram onboarding and help handlers."""

from __future__ import annotations

from typing import Any

from telegram import BotCommand, BotCommandScopeChat, Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

from app.bot.client import BackendError
from app.bot.handlers.common import get_backend, report_backend_error, user_details


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    details = user_details(update)
    try:
        await get_backend(context).register_user(**details)
        commands = await get_backend(context).get_commands(details["telegram_id"])
    except BackendError as error:
        await report_backend_error(update, error)
        return

    await _set_command_menu(update, context, commands)

    if update.effective_message is not None:
        await update.effective_message.reply_text(
            "Welcome to AndmtaBot.\n\nYour available commands are now in the bot menu."
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    details = user_details(update)
    try:
        commands = await get_backend(context).get_commands(details["telegram_id"])
    except BackendError as error:
        await report_backend_error(update, error)
        return
    await _set_command_menu(update, context, commands)
    if update.effective_message is not None:
        lines = [f"/{item['name']} - {item['description']}" for item in commands]
        await update.effective_message.reply_text("Available commands:\n" + "\n".join(lines))


async def _set_command_menu(
    update: Update, context: ContextTypes.DEFAULT_TYPE, commands: list[dict[str, Any]]
) -> None:
    chat = update.effective_chat
    if chat is None:
        return
    try:
        await context.bot.set_my_commands(
            [BotCommand(command["name"], command["description"]) for command in commands],
            scope=BotCommandScopeChat(chat_id=chat.id),
        )
    except TelegramError:
        # Command discovery should not prevent normal bot use if Telegram rejects the update.
        return
