"""Workbook and quiz creation handlers."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from app.bot.client import BackendError
from app.bot.handlers.common import get_backend, report_backend_error, user_details


async def new_workbook(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    title = " ".join(args).strip()
    if not title:
        await message.reply_text("Usage: /newworkbook <title>")
        return

    try:
        workbook = await get_backend(context).create_workbook(
            owner_telegram_id=user_details(update)["telegram_id"], title=title
        )
    except BackendError as error:
        await report_backend_error(update, error)
        return

    await message.reply_text(f"Workbook created: {workbook['title']} (id: {workbook['id']})")


async def list_workbooks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return

    try:
        workbooks = await get_backend(context).list_workbooks(user_details(update)["telegram_id"])
    except BackendError as error:
        await report_backend_error(update, error)
        return

    if not workbooks:
        await message.reply_text("You do not have any workbooks yet.")
        return
    lines = [f"{item['id']}: {item['title']}" for item in workbooks]
    await message.reply_text("Your workbooks:\n" + "\n".join(lines))


async def new_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) < 2:
        await message.reply_text("Usage: /newquiz <workbook_id> <title>")
        return

    try:
        workbook_id = int(args[0])
    except ValueError:
        await message.reply_text("The workbook id must be a number.")
        return

    try:
        quiz = await get_backend(context).create_quiz(
            workbook_id, " ".join(args[1:]), user_details(update)["telegram_id"]
        )
    except BackendError as error:
        await report_backend_error(update, error)
        return

    await message.reply_text(f"Quiz created: {quiz['title']} (id: {quiz['id']})")


async def submit_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) != 1:
        await message.reply_text("Usage: /submitquiz <quiz_id>")
        return

    try:
        quiz_id = int(args[0])
        quiz = await get_backend(context).submit_quiz(quiz_id, user_details(update)["telegram_id"])
    except ValueError:
        await message.reply_text("The quiz id must be a number.")
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return

    await message.reply_text(f"Quiz submitted for approval: {quiz['title']}")


async def approve_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) != 1:
        await message.reply_text("Usage: /approvequiz <quiz_id>")
        return
    try:
        quiz_id = int(args[0])
        quiz = await get_backend(context).approve_quiz(quiz_id, user_details(update)["telegram_id"])
    except ValueError:
        await message.reply_text("The quiz id must be a number.")
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return
    await message.reply_text(f"Quiz published: {quiz['title']}")


async def list_quizzes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) != 1:
        await message.reply_text("Usage: /quizzes <workbook_id>")
        return

    try:
        workbook_id = int(args[0])
        quizzes = await get_backend(context).list_quizzes(
            workbook_id, user_details(update)["telegram_id"]
        )
    except ValueError:
        await message.reply_text("The workbook id must be a number.")
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return

    if not quizzes:
        await message.reply_text("This workbook has no quizzes yet.")
        return
    lines = [f"{item['id']}: {item['title']} ({item['status']})" for item in quizzes]
    await message.reply_text("Quizzes:\n" + "\n".join(lines))


async def new_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return

    raw = " ".join(context.args or [])
    parts = [part.strip() for part in raw.split("|")]
    if len(parts) < 5:
        await message.reply_text(
            "Usage: /newquestion <quiz_id> | prompt | choice1 | choice2 | ... | correct_index"
        )
        return

    try:
        quiz_id = int(parts[0])
        correct_option = int(parts[-1])
    except ValueError:
        await message.reply_text("The quiz id and correct index must be numbers.")
        return

    prompt = parts[1]
    choices = parts[2:-1]
    if correct_option < 0 or correct_option >= len(choices):
        await message.reply_text("The correct index must match one of the choices.")
        return

    try:
        await get_backend(context).add_question(
            quiz_id,
            prompt,
            choices,
            correct_option,
            user_details(update)["telegram_id"],
        )
    except BackendError as error:
        await report_backend_error(update, error)
        return

    await message.reply_text("Question added.")
