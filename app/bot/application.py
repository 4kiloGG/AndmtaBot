"""Telegram application setup."""

from __future__ import annotations

from typing import Any

from telegram.ext import Application, ApplicationBuilder, CallbackQueryHandler, CommandHandler

from app.bot.client import BackendClient
from app.bot.errors import handle_error
from app.bot.handlers.admin import (
    grant_access,
    grant_admin,
    list_admins,
    list_members,
    revoke_access,
    revoke_admin,
)
from app.bot.handlers.quiz import answer_callback, feedback_callback, take_quiz
from app.bot.handlers.start import help_command, start
from app.bot.handlers.workbooks import (
    approve_quiz,
    list_quizzes,
    list_workbooks,
    new_question,
    new_questions,
    new_quiz,
    new_workbook,
    set_quiz_time,
    submit_quiz,
)
from app.config import Settings, get_settings


async def _close_backend(application: Application[Any, Any, Any, Any, Any, Any]) -> None:
    backend = application.bot_data.get("backend")
    if isinstance(backend, BackendClient):
        await backend.close()


def build_application(
    settings: Settings | None = None,
) -> Application[Any, Any, Any, Any, Any, Any]:
    settings = settings or get_settings()
    if not settings.telegram_bot_token:
        raise ValueError("ANDMTABOT_TELEGRAM_BOT_TOKEN is required to start the bot")

    if not settings.bot_api_key.strip():
        raise ValueError("ANDMTABOT_BOT_API_KEY is required to start the bot")

    application = (
        ApplicationBuilder()
        .token(settings.telegram_bot_token)
        .post_shutdown(_close_backend)
        .build()
    )
    application.bot_data["backend"] = BackendClient(settings.api_base_url, settings.bot_api_key)

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("newworkbook", new_workbook))
    application.add_handler(CommandHandler("workbooks", list_workbooks))
    application.add_handler(CommandHandler("newquiz", new_quiz))
    application.add_handler(CommandHandler("quizzes", list_quizzes))
    application.add_handler(CommandHandler("newquestion", new_question))
    application.add_handler(CommandHandler("newquestions", new_questions))
    application.add_handler(CommandHandler("submitquiz", submit_quiz))
    application.add_handler(CommandHandler("publish", submit_quiz))
    application.add_handler(CommandHandler("approvequiz", approve_quiz))
    application.add_handler(CommandHandler("quiztime", set_quiz_time))
    application.add_handler(CommandHandler("quiz", take_quiz))
    application.add_handler(CommandHandler("admins", list_admins))
    application.add_handler(CommandHandler("grantadmin", grant_admin))
    application.add_handler(CommandHandler("revokeadmin", revoke_admin))
    application.add_handler(CommandHandler("members", list_members))
    application.add_handler(CommandHandler("grantaccess", grant_access))
    application.add_handler(CommandHandler("removeaccess", revoke_access))
    application.add_handler(CallbackQueryHandler(answer_callback, pattern=r"^answer:"))
    application.add_handler(CallbackQueryHandler(feedback_callback, pattern=r"^feedback:"))
    application.add_error_handler(handle_error)
    return application


def run_bot(settings: Settings | None = None) -> None:
    build_application(settings).run_polling()
