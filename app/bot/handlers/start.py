"""Telegram onboarding and help handlers."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from app.bot.client import BackendError
from app.bot.handlers.common import get_backend, report_backend_error, user_details


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        await get_backend(context).register_user(**user_details(update))
    except BackendError as error:
        await report_backend_error(update, error)
        return

    if update.effective_message is not None:
        await update.effective_message.reply_text(
            "Welcome to AndmtaBot.\n\nUse /help to see the available commands."
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    del context
    if update.effective_message is not None:
        await update.effective_message.reply_text(
            "Available commands:\n"
            "/start - register and open the bot\n"
            "/newworkbook <title> - create a workbook\n"
            "/workbooks - list your workbooks\n"
            "/newquiz <workbook_id> <title> - create a quiz\n"
            "/quizzes <workbook_id> - list quizzes in a workbook\n"
            "/newquestion <quiz_id> | prompt | choice1 | choice2 | correct_index\n"
            "/publish <quiz_id> - publish a quiz\n"
            "/quiz <quiz_id> - take a published quiz"
        )
