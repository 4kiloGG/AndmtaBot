"""Inline-button quiz-taking flow."""

from __future__ import annotations

import asyncio
from typing import TypedDict, cast

from telegram import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from app.bot.client import BackendError
from app.bot.handlers.common import get_backend, report_backend_error, user_details


class QuizQuestion(TypedDict):
    id: int
    prompt: str
    choices: list[str]


class QuizSession(TypedDict):
    attempt_id: int
    questions: list[QuizQuestion]
    index: int
    deadline: float | None


def _get_session(context: ContextTypes.DEFAULT_TYPE) -> QuizSession | None:
    if context.user_data is None:
        return None
    session = context.user_data.get("quiz_session")
    if not isinstance(session, dict):
        return None
    return cast(QuizSession, session)


def _question_markup(attempt_id: int, question: QuizQuestion) -> InlineKeyboardMarkup:
    question_id = question["id"]
    choices = question["choices"]
    keyboard = [
        [
            InlineKeyboardButton(
                str(choice), callback_data=f"answer:{attempt_id}:{question_id}:{index}"
            )
        ]
        for index, choice in enumerate(choices)
    ]
    return InlineKeyboardMarkup(keyboard)


async def take_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    if len(args) != 1:
        await message.reply_text("Usage: /quiz <quiz_id>")
        return

    try:
        quiz_id = int(args[0])
        backend = get_backend(context)
        quiz = await backend.get_quiz(quiz_id, user_details(update)["telegram_id"])
        attempt = await backend.start_attempt(quiz_id, user_details(update)["telegram_id"])
        questions = cast(
            list[QuizQuestion],
            await backend.list_questions(quiz_id, user_details(update)["telegram_id"]),
        )
    except ValueError:
        await message.reply_text("The quiz id must be a number.")
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return

    if not questions:
        await message.reply_text("This quiz has no questions yet.")
        return

    if context.user_data is None:
        return
    context.user_data["quiz_session"] = {
        "attempt_id": attempt["id"],
        "questions": questions,
        "index": 0,
        "deadline": None,
    }
    if quiz.get("time_limit_seconds"):
        context.user_data["quiz_session"]["deadline"] = (
            asyncio.get_running_loop().time() + quiz["time_limit_seconds"]
        )
        await message.reply_text(
            f"You have {quiz['time_limit_seconds'] // 60} minutes to complete this quiz."
        )
    await _send_current_question(update, context)


async def answer_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer()

    session = _get_session(context)
    if session is None:
        await query.edit_message_text("This quiz session has expired. Start it again with /quiz.")
        return

    try:
        if query.data is None:
            raise ValueError
        _, attempt_id, question_id, selected_option = query.data.split(":")
        if int(attempt_id) != session["attempt_id"]:
            raise ValueError
        question = session["questions"][session["index"]]
        if int(question_id) != question["id"]:
            raise ValueError
        result = await get_backend(context).save_answer(
            int(attempt_id),
            int(question_id),
            int(selected_option),
            user_details(update)["telegram_id"],
        )
    except (BackendError, ValueError, IndexError, KeyError) as error:
        if isinstance(error, BackendError):
            await report_backend_error(update, error)
        else:
            await query.edit_message_text("That answer is no longer active. Start the quiz again.")
        return

    await query.edit_message_text("Correct!" if result["is_correct"] else "Incorrect.")
    await asyncio.sleep(1)
    session["index"] += 1
    if session["index"] >= len(session["questions"]):
        try:
            result = await get_backend(context).submit_attempt(
                session["attempt_id"], user_details(update)["telegram_id"]
            )
        except BackendError as error:
            await report_backend_error(update, error)
            return
        if context.user_data is not None:
            context.user_data.pop("quiz_session", None)
        if result["status"] == "timed_out":
            completion_text = (
                f"Time expired. Score: {result['score']}/{result['total_questions']}"
            )
        else:
            completion_text = (
                f"Quiz complete. Score: {result['score']}/{result['total_questions']}\n"
                + (
                    "This score counts."
                    if result["counts_for_score"]
                    else "This retry is recorded, but only your first score counts."
                )
            )
        await query.edit_message_text(completion_text)
        return

    await _edit_current_question(query, context)


async def _send_current_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    session = _get_session(context)
    if session is None:
        return
    question = session["questions"][session["index"]]
    message = update.effective_message
    if message is not None:
        await message.reply_text(
            f"Question {session['index'] + 1}: {question['prompt']}",
            reply_markup=_question_markup(session["attempt_id"], question),
        )


async def _edit_current_question(query: CallbackQuery, context: ContextTypes.DEFAULT_TYPE) -> None:
    session = _get_session(context)
    if session is None:
        return
    question = session["questions"][session["index"]]
    await query.edit_message_text(
        f"Question {session['index'] + 1}: {question['prompt']}",
        reply_markup=_question_markup(session["attempt_id"], question),
    )
