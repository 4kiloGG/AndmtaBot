"""Basic API endpoints that a Telegram bot can call for the MVP workflow."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.entities import (
    Answer,
    AttemptStatus,
    Question,
    Quiz,
    QuizAttempt,
    QuizStatus,
    User,
    Workbook,
    WorkbookMember,
    WorkbookRole,
)
from app.schemas.bot import (
    AnswerCreate,
    AttemptCreate,
    AttemptResponse,
    QuestionCreate,
    QuestionResponse,
    QuizCreate,
    QuizResponse,
    UserCreate,
    UserResponse,
    WorkbookCreate,
    WorkbookResponse,
)

router = APIRouter()
DbSession = Annotated[AsyncSession, Depends(get_db)]


async def _get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="Telegram user is not registered")
    return user


async def _get_quiz(session: AsyncSession, quiz_id: int) -> Quiz:
    quiz = await session.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")
    return quiz


@router.get("/status", tags=["status"])
async def status_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["users"]
)
async def register_user(payload: UserCreate, session: DbSession) -> User:
    """Create or update a user from an incoming Telegram profile."""
    result = await session.execute(select(User).where(User.telegram_id == payload.telegram_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(**payload.model_dump())
        session.add(user)
    else:
        user.username = payload.username
        user.first_name = payload.first_name

    await session.commit()
    await session.refresh(user)
    return user


@router.get("/users/{telegram_id}", response_model=UserResponse, tags=["users"])
async def get_user(telegram_id: int, session: DbSession) -> User:
    return await _get_user_by_telegram_id(session, telegram_id)


@router.post(
    "/workbooks",
    response_model=WorkbookResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["workbooks"],
)
async def create_workbook(payload: WorkbookCreate, session: DbSession) -> Workbook:
    owner = await _get_user_by_telegram_id(session, payload.owner_telegram_id)
    workbook = Workbook(
        owner_id=owner.id,
        title=payload.title,
        description=payload.description,
    )
    session.add(workbook)
    await session.flush()
    session.add(
        WorkbookMember(
            workbook_id=workbook.id,
            user_id=owner.id,
            role=WorkbookRole.OWNER.value,
        )
    )
    await session.commit()
    await session.refresh(workbook)
    return workbook


@router.get("/workbooks", response_model=list[WorkbookResponse], tags=["workbooks"])
async def list_workbooks(owner_telegram_id: int, session: DbSession) -> list[Workbook]:
    owner = await _get_user_by_telegram_id(session, owner_telegram_id)
    result = await session.execute(select(Workbook).where(Workbook.owner_id == owner.id))
    return list(result.scalars().all())


@router.get("/workbooks/{workbook_id}", response_model=WorkbookResponse, tags=["workbooks"])
async def get_workbook(workbook_id: int, session: DbSession) -> Workbook:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    return workbook


@router.post(
    "/workbooks/{workbook_id}/quizzes",
    response_model=QuizResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["quizzes"],
)
async def create_quiz(workbook_id: int, payload: QuizCreate, session: DbSession) -> Quiz:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")

    quiz = Quiz(workbook_id=workbook.id, title=payload.title, description=payload.description)
    session.add(quiz)
    await session.commit()
    await session.refresh(quiz)
    return quiz


@router.get("/quizzes/{quiz_id}", response_model=QuizResponse, tags=["quizzes"])
async def get_quiz(quiz_id: int, session: DbSession) -> Quiz:
    return await _get_quiz(session, quiz_id)


@router.get(
    "/workbooks/{workbook_id}/quizzes",
    response_model=list[QuizResponse],
    tags=["quizzes"],
)
async def list_quizzes(workbook_id: int, session: DbSession) -> list[Quiz]:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    result = await session.execute(
        select(Quiz).where(Quiz.workbook_id == workbook_id).order_by(Quiz.id)
    )
    return list(result.scalars().all())


@router.post("/quizzes/{quiz_id}/publish", response_model=QuizResponse, tags=["quizzes"])
async def publish_quiz(quiz_id: int, session: DbSession) -> Quiz:
    quiz = await _get_quiz(session, quiz_id)
    result = await session.execute(select(Question).where(Question.quiz_id == quiz_id))
    if not result.scalars().first():
        raise HTTPException(status_code=400, detail="A quiz needs at least one question")

    quiz.status = QuizStatus.PUBLISHED.value
    await session.commit()
    await session.refresh(quiz)
    return quiz


@router.post(
    "/quizzes/{quiz_id}/questions",
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["questions"],
)
async def add_question(quiz_id: int, payload: QuestionCreate, session: DbSession) -> Question:
    await _get_quiz(session, quiz_id)
    if payload.correct_option >= len(payload.choices):
        raise HTTPException(status_code=422, detail="correct_option must point to a choice")

    result = await session.execute(select(Question).where(Question.quiz_id == quiz_id))
    position = len(result.scalars().all()) + 1
    question = Question(
        quiz_id=quiz_id,
        position=position,
        prompt=payload.prompt,
        choices=payload.choices,
        correct_option=payload.correct_option,
    )
    session.add(question)
    await session.commit()
    await session.refresh(question)
    return question


@router.get(
    "/quizzes/{quiz_id}/questions", response_model=list[QuestionResponse], tags=["questions"]
)
async def list_questions(quiz_id: int, session: DbSession) -> list[Question]:
    await _get_quiz(session, quiz_id)
    result = await session.execute(
        select(Question).where(Question.quiz_id == quiz_id).order_by(Question.position)
    )
    return list(result.scalars().all())


@router.post(
    "/quizzes/{quiz_id}/attempts",
    response_model=AttemptResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["attempts"],
)
async def start_attempt(quiz_id: int, payload: AttemptCreate, session: DbSession) -> QuizAttempt:
    quiz = await _get_quiz(session, quiz_id)
    if quiz.status != QuizStatus.PUBLISHED.value:
        raise HTTPException(status_code=400, detail="Quiz is not published")
    user = await _get_user_by_telegram_id(session, payload.telegram_user_id)
    attempts_result = await session.execute(
        select(QuizAttempt.attempt_number)
        .where(QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.attempt_number.desc())
    )
    last_attempt_number = attempts_result.scalars().first()
    attempt_number = (last_attempt_number or 0) + 1
    if attempt_number > quiz.max_attempts:
        raise HTTPException(status_code=400, detail="Maximum quiz attempts reached")

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_id=user.id,
        attempt_number=attempt_number,
    )
    session.add(attempt)
    await session.commit()
    await session.refresh(attempt)
    return attempt


@router.post("/attempts/{attempt_id}/answers/{question_id}", tags=["attempts"])
async def save_answer(
    attempt_id: int,
    question_id: int,
    payload: AnswerCreate,
    session: DbSession,
) -> dict[str, object]:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=400, detail="Attempt is already completed")

    question = await session.get(Question, question_id)
    if question is None or question.quiz_id != attempt.quiz_id:
        raise HTTPException(status_code=404, detail="Question not found for this attempt")
    if payload.selected_option >= len(question.choices):
        raise HTTPException(status_code=422, detail="selected_option must point to a choice")

    result = await session.execute(
        select(Answer).where(Answer.attempt_id == attempt_id, Answer.question_id == question_id)
    )
    answer = result.scalar_one_or_none()
    is_correct = payload.selected_option == question.correct_option
    if answer is None:
        answer = Answer(
            attempt_id=attempt_id,
            question_id=question_id,
            selected_option=payload.selected_option,
            is_correct=is_correct,
            answer_given=payload.selected_option,
            points_earned=question.points if is_correct else 0,
        )
        session.add(answer)
    else:
        answer.selected_option = payload.selected_option
        answer.is_correct = is_correct
        answer.answer_given = payload.selected_option
        answer.points_earned = question.points if is_correct else 0

    await session.commit()
    return {"status": "saved", "question_id": question_id, "is_correct": is_correct}


@router.post("/attempts/{attempt_id}/submit", response_model=AttemptResponse, tags=["attempts"])
async def submit_attempt(attempt_id: int, session: DbSession) -> QuizAttempt:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status == AttemptStatus.COMPLETED.value:
        return attempt

    questions_result = await session.execute(
        select(Question).where(Question.quiz_id == attempt.quiz_id)
    )
    questions = list(questions_result.scalars().all())
    answers_result = await session.execute(select(Answer).where(Answer.attempt_id == attempt.id))
    answers = list(answers_result.scalars().all())
    max_points = sum(float(question.points or 0) for question in questions)
    total_points = sum(float(answer.points_earned or 0) for answer in answers)

    attempt.status = AttemptStatus.COMPLETED.value
    attempt.score = sum(answer.is_correct for answer in answers)
    attempt.total_questions = len(questions)
    attempt.total_points = total_points
    attempt.max_points = max_points
    attempt.score_percent = round((total_points / max_points) * 100, 2) if max_points else 0
    attempt.completed_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(attempt)
    return attempt


@router.get("/attempts/{attempt_id}", response_model=AttemptResponse, tags=["attempts"])
async def get_attempt(attempt_id: int, session: DbSession) -> QuizAttempt:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    return attempt


api_router = router
