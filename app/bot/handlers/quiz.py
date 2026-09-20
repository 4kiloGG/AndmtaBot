"""Inline-button quiz-taking flow."""

from __future__ import annotations

import asyncio
from typing import Any, TypedDict, cast

from telegram import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

from app.bot.client import BackendError
from app.bot.handlers.common import get_backend, report_backend_error, user_details


class QuizQuestion(TypedDict):
    id: int
    quiz_id: int
    prompt: str
    choices: list[str]


class QuizSession(TypedDict):
    attempt_id: int
    questions: list[QuizQuestion]
    index: int
    deadline: float | None
    countdown_task: asyncio.Task[None] | None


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


def _feedback_markup(
    question: QuizQuestion, selected_option: int, correct_option: int
) -> InlineKeyboardMarkup:
    keyboard = []
    for index, choice in enumerate(question["choices"]):
        marker = "🟢" if index == correct_option else "🔴" if index == selected_option else "⚪"
        keyboard.append(
            [InlineKeyboardButton(f"{marker} {choice}", callback_data="feedback:noop")]
        )
    return InlineKeyboardMarkup(keyboard)


async def feedback_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query is not None:
        await update.callback_query.answer()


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
        questions = [question for question in questions if question["quiz_id"] == quiz_id]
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
        "countdown_task": None,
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
        _cancel_countdown(session)
        result = await get_backend(context).save_answer(
            int(attempt_id),
            int(question_id),
            int(selected_option),
            user_details(update)["telegram_id"],
        )
    except (BackendError, ValueError, IndexError, KeyError) as error:
        if isinstance(error, BackendError):
            if "time limit" in str(error).lower():
                await query.edit_message_text("Time expired. Start the quiz again to retry.")
            else:
                await report_backend_error(update, error)
        else:
            await query.edit_message_text("That answer is no longer active. Start the quiz again.")
        return

    await query.edit_message_text(
        "Correct!" if result["is_correct"] else "Incorrect.",
        reply_markup=_feedback_markup(
            question, int(selected_option), int(result["correct_option"])
        ),
    )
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
        sent_message = await message.reply_text(
            _question_text(session, question),
            reply_markup=_question_markup(session["attempt_id"], question),
        )
        _start_countdown(session, sent_message, question)


async def _edit_current_question(query: CallbackQuery, context: ContextTypes.DEFAULT_TYPE) -> None:
    session = _get_session(context)
    if session is None:
        return
    question = session["questions"][session["index"]]
    await query.edit_message_text(
        _question_text(session, question),
        reply_markup=_question_markup(session["attempt_id"], question),
    )
    if query.message is not None:
        _start_countdown(session, query.message, question)


def _question_text(session: QuizSession, question: QuizQuestion) -> str:
    text = f"Question {session['index'] + 1}: {question['prompt']}"
    deadline = session.get("deadline")
    if deadline is not None:
        remaining = max(0, int(deadline - asyncio.get_running_loop().time()))
        text += f"\n\nTime remaining: {remaining // 60:02d}:{remaining % 60:02d}"
    return text


def _cancel_countdown(session: QuizSession) -> None:
    task = session.get("countdown_task")
    if task is not None and not task.done():
        task.cancel()
    session["countdown_task"] = None


def _start_countdown(
    session: QuizSession, message: Any, question: QuizQuestion
) -> None:
    _cancel_countdown(session)
    if session.get("deadline") is None or not hasattr(message, "edit_text"):
        return
    session["countdown_task"] = asyncio.create_task(
        _countdown_message(session, message, question)
    )


async def _countdown_message(
    session: QuizSession, message: Any, question: QuizQuestion
) -> None:
    deadline = session["deadline"]
    if deadline is None:
        return
    try:
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                await message.edit_text("Time expired. Start the quiz again to retry.")
                return
            await message.edit_text(
                _question_text(session, question),
                reply_markup=_question_markup(session["attempt_id"], question),
            )
            await asyncio.sleep(1)
    except (asyncio.CancelledError, TelegramError):
        return
