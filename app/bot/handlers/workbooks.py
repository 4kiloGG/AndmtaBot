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
        await message.reply_text("Usage: /newquiz <workbook_id> [minutes] <title>")
        return

    try:
        workbook_id = int(args[0])
    except ValueError:
        await message.reply_text("The workbook id must be a number.")
        return

    time_limit_seconds = 45
    title_start = 1
    if len(args) >= 3:
        try:
            time_limit_seconds = int(args[1]) * 60
            if time_limit_seconds <= 0:
                raise ValueError
            title_start = 2
        except ValueError:
            time_limit_seconds = 45

    try:
        quiz = await get_backend(context).create_quiz(
            workbook_id,
            " ".join(args[title_start:]),
            user_details(update)["telegram_id"],
            time_limit_seconds,
        )
    except BackendError as error:
        await report_backend_error(update, error)
        return

    time_text = (
        f"; time limit: {time_limit_seconds} seconds"
        if time_limit_seconds < 60
        else f"; time limit: {time_limit_seconds // 60} minutes"
    )
    await message.reply_text(f"Quiz created: {quiz['title']} (id: {quiz['id']}){time_text}")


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


async def set_quiz_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) != 2:
        await message.reply_text("Usage: /quiztime <quiz_id> <minutes>")
        return
    try:
        quiz_id = int(args[0])
        minutes = int(args[1])
        if minutes <= 0:
            raise ValueError
        quiz = await get_backend(context).update_quiz_time(
            quiz_id, minutes * 60, user_details(update)["telegram_id"]
        )
    except ValueError:
        await message.reply_text("Quiz id and minutes must be positive numbers.")
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return
    await message.reply_text(f"Time limit set to {minutes} minutes for {quiz['title']}.")


async def list_quizzes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) > 1:
        await message.reply_text("Usage: /quizzes [workbook_id]")
        return

    try:
        if args:
            workbook_id = int(args[0])
            quizzes = await get_backend(context).list_quizzes(
                workbook_id, user_details(update)["telegram_id"]
            )
        else:
            quizzes = await get_backend(context).list_available_quizzes(
                user_details(update)["telegram_id"]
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
    lines = [
        f"Quiz {item['id']}: {item['title']} (workbook {item['workbook_id']})"
        for item in quizzes
    ]
    await message.reply_text("Available quizzes:\n" + "\n".join(lines))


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


async def new_questions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    lines = (message.text or "").splitlines()
    if len(lines) < 2:
        await message.reply_text(
            "Usage:\n/newquestions <quiz_id>\n"
            "Question | choice1 | choice2 | ... | correct_index\n"
            "Question 2 | choice1 | choice2 | ... | correct_index"
        )
        return
    command_parts = lines[0].split()
    if len(command_parts) != 2:
        await message.reply_text("The first line must be /newquestions <quiz_id>.")
        return
    try:
        quiz_id = int(command_parts[1])
        questions: list[dict[str, object]] = []
        for line_number, line in enumerate(lines[1:], start=2):
            parts = [part.strip() for part in line.split("|")]
            if len(parts) < 4:
                raise ValueError(f"Line {line_number} needs a prompt, two choices, and an index")
            correct_option = int(parts[-1])
            choices = parts[1:-1]
            if len(choices) < 2 or correct_option < 0 or correct_option >= len(choices):
                raise ValueError(f"Line {line_number} has an invalid choice index")
            questions.append(
                {"prompt": parts[0], "choices": choices, "correct_option": correct_option}
            )
        created = await get_backend(context).add_questions_bulk(
            quiz_id, questions, user_details(update)["telegram_id"]
        )
    except ValueError as error:
        await message.reply_text(str(error))
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return
    await message.reply_text(f"Added {len(created)} questions.")
