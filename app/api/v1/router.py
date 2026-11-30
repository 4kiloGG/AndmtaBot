"""API endpoints for the Telegram quiz workflow and access control."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.bot_auth import require_bot_api_key
from app.core.permission_service import (
    ROLE_LEVELS,
    AccessDeniedError,
    PermissionLevel,
    PermissionService,
)
from app.db.session import get_db
from app.models.entities import (
    Answer,
    AttemptStatus,
    AuditLog,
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
    AdminResponse,
    AnswerCreate,
    AttemptCreate,
    AttemptResponse,
    BulkQuestionCreate,
    CommandResponse,
    MemberGrant,
    MemberResponse,
    QuestionCreate,
    QuestionResponse,
    QuizCreate,
    QuizResponse,
    QuizTimeUpdate,
    UserCreate,
    UserResponse,
    WorkbookCreate,
    WorkbookResponse,
)

router = APIRouter(dependencies=[Depends(require_bot_api_key)])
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


async def _get_current_user(
    session: DbSession,
    current_telegram_id: Annotated[int | None, Header(alias="X-Telegram-User-Id")] = None,
) -> User:
    if current_telegram_id is None:
        raise HTTPException(status_code=401, detail="Telegram user header is required")
    return await _get_user_by_telegram_id(session, current_telegram_id)


CurrentUser = Annotated[User, Depends(_get_current_user)]


async def _require_access(session: AsyncSession, user: User, workbook_id: int, action: str) -> None:
    try:
        await PermissionService(session, get_settings()).require(workbook_id, user, action)
    except AccessDeniedError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error


def _is_system_admin(user: User) -> bool:
    settings = get_settings()
    return user.is_admin or user.telegram_id == settings.master_admin_telegram_id


def _require_master_admin(user: User) -> None:
    if user.telegram_id != get_settings().master_admin_telegram_id:
        raise HTTPException(status_code=403, detail="Master admin access is required")


def _attempt_has_expired(attempt: QuizAttempt, quiz: Quiz) -> bool:
    if quiz.time_limit_seconds is None:
        return False
    started_at = attempt.started_at
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=UTC)
    return datetime.now(UTC) >= started_at + timedelta(seconds=quiz.time_limit_seconds)


async def _has_access(session: AsyncSession, user: User, workbook_id: int, action: str) -> bool:
    try:
        await PermissionService(session, get_settings()).require(workbook_id, user, action)
    except AccessDeniedError:
        return False
    return True


@router.get("/status", tags=["status"])
async def status_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["users"]
)
async def register_user(payload: UserCreate, session: DbSession) -> User:
    """Create or update a user from an incoming Telegram profile."""
    is_master_admin = payload.telegram_id == get_settings().master_admin_telegram_id
    result = await session.execute(select(User).where(User.telegram_id == payload.telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(**payload.model_dump(), is_admin=is_master_admin)
        session.add(user)
    else:
        user.username = payload.username
        user.first_name = payload.first_name
        user.last_active_at = datetime.now(UTC)
        if is_master_admin:
            user.is_admin = True
    await session.commit()
    await session.refresh(user)
    return user


@router.get("/users/{telegram_id}", response_model=UserResponse, tags=["users"])
async def get_user(telegram_id: int, current_user: CurrentUser, session: DbSession) -> User:
    if telegram_id != current_user.telegram_id and not _is_system_admin(current_user):
        raise HTTPException(status_code=403, detail="You can only view your own profile")
    return await _get_user_by_telegram_id(session, telegram_id)


@router.get("/users/{telegram_id}/commands", response_model=list[CommandResponse], tags=["users"])
async def get_user_commands(
    telegram_id: int, current_user: CurrentUser, session: DbSession
) -> list[CommandResponse]:
    if telegram_id != current_user.telegram_id:
        raise HTTPException(status_code=403, detail="You can only view your own commands")

    commands = [
        CommandResponse(name="start", description="Register or refresh your bot access"),
        CommandResponse(name="help", description="Show your available commands"),
        CommandResponse(name="newworkbook", description="Create a workbook"),
        CommandResponse(name="workbooks", description="List your workbooks"),
        CommandResponse(name="quizzes", description="List all available quizzes"),
        CommandResponse(name="quiz", description="Take a published quiz"),
    ]
    system_admin = _is_system_admin(current_user)
    if system_admin:
        level = PermissionLevel.SYSTEM_ADMIN
    else:
        result = await session.execute(
            select(WorkbookMember.role).where(WorkbookMember.user_id == current_user.id)
        )
        levels = [ROLE_LEVELS.get(role, PermissionLevel.VIEWER) for role in result.scalars()]
        owner_result = await session.execute(
            select(Workbook.id).where(Workbook.owner_id == current_user.id).limit(1)
        )
        level = (
            PermissionLevel.OWNER
            if owner_result.scalar_one_or_none()
            else max(levels, default=PermissionLevel.VIEWER)
        )

    if level >= PermissionLevel.EDITOR:
        commands.extend(
            [
                CommandResponse(
                    name="newquiz", description="Create a quiz with optional time limit"
                ),
                CommandResponse(name="quiztime", description="Set a quiz time limit"),
            ]
        )
    if level >= PermissionLevel.CONTRIBUTOR:
        commands.extend(
            [
                CommandResponse(name="newquestion", description="Add a question with 2+ choices"),
                CommandResponse(name="newquestions", description="Add multiple questions at once"),
                CommandResponse(name="submitquiz", description="Submit a quiz for approval"),
            ]
        )
    if level >= PermissionLevel.ADMIN:
        commands.extend(
            [
                CommandResponse(name="members", description="List workbook members"),
                CommandResponse(name="grantaccess", description="Grant workbook access"),
                CommandResponse(name="removeaccess", description="Remove workbook access"),
                CommandResponse(name="approvequiz", description="Approve a quiz for publishing"),
            ]
        )
    if system_admin:
        commands.extend(
            [
                CommandResponse(name="admins", description="List system admins"),
                CommandResponse(name="grantadmin", description="Grant system admin access"),
                CommandResponse(name="revokeadmin", description="Revoke system admin access"),
            ]
        )
    return commands


@router.get("/admin/users", response_model=list[AdminResponse], tags=["admin"])
async def list_admin_users(current_user: CurrentUser, session: DbSession) -> list[User]:
    _require_master_admin(current_user)
    result = await session.execute(select(User).where(User.is_admin).order_by(User.id))
    return list(result.scalars().all())


@router.post("/admin/users/{telegram_id}/admin", response_model=AdminResponse, tags=["admin"])
async def grant_admin(telegram_id: int, current_user: CurrentUser, session: DbSession) -> User:
    _require_master_admin(current_user)
    target = await _get_user_by_telegram_id(session, telegram_id)
    target.is_admin = True
    session.add(
        AuditLog(
            user_id=current_user.id,
            action="admin_granted",
            entity_type="user",
            entity_id=target.id,
            new_value={"telegram_id": telegram_id, "is_admin": True},
        )
    )
    await session.commit()
    await session.refresh(target)
    return target


@router.delete("/admin/users/{telegram_id}/admin", response_model=AdminResponse, tags=["admin"])
async def revoke_admin(telegram_id: int, current_user: CurrentUser, session: DbSession) -> User:
    _require_master_admin(current_user)
    if telegram_id == get_settings().master_admin_telegram_id:
        raise HTTPException(status_code=400, detail="The master admin cannot be revoked")
    target = await _get_user_by_telegram_id(session, telegram_id)
    target.is_admin = False
    session.add(
        AuditLog(
            user_id=current_user.id,
            action="admin_revoked",
            entity_type="user",
            entity_id=target.id,
            new_value={"telegram_id": telegram_id, "is_admin": False},
        )
    )
    await session.commit()
    await session.refresh(target)
    return target


@router.post(
    "/workbooks",
    response_model=WorkbookResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["workbooks"],
)
async def create_workbook(
    payload: WorkbookCreate, current_user: CurrentUser, session: DbSession
) -> Workbook:
    if payload.owner_telegram_id != current_user.telegram_id:
        raise HTTPException(status_code=403, detail="A workbook must be owned by its creator")
    workbook = Workbook(
        owner_id=current_user.id, title=payload.title, description=payload.description
    )
    session.add(workbook)
    await session.flush()
    session.add(
        WorkbookMember(
            workbook_id=workbook.id,
            user_id=current_user.id,
            role=WorkbookRole.OWNER.value,
            granted_by_id=current_user.id,
        )
    )
    await session.commit()
    await session.refresh(workbook)
    return workbook


@router.get("/workbooks", response_model=list[WorkbookResponse], tags=["workbooks"])
async def list_workbooks(
    owner_telegram_id: int, current_user: CurrentUser, session: DbSession
) -> list[Workbook]:
    if owner_telegram_id != current_user.telegram_id:
        raise HTTPException(status_code=403, detail="You can only list your own workbooks")
    result = await session.execute(
        select(Workbook)
        .outerjoin(WorkbookMember, WorkbookMember.workbook_id == Workbook.id)
        .where(or_(Workbook.owner_id == current_user.id, WorkbookMember.user_id == current_user.id))
        .distinct()
    )
    return list(result.scalars().all())


@router.get("/workbooks/{workbook_id}", response_model=WorkbookResponse, tags=["workbooks"])
async def get_workbook(workbook_id: int, current_user: CurrentUser, session: DbSession) -> Workbook:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    await _require_access(session, current_user, workbook_id, "view_workbook")
    return workbook


@router.post(
    "/workbooks/{workbook_id}/members", response_model=MemberResponse, tags=["permissions"]
)
async def grant_workbook_member(
    workbook_id: int,
    payload: MemberGrant,
    current_user: CurrentUser,
    session: DbSession,
) -> MemberResponse:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    await _require_access(session, current_user, workbook_id, "manage_permissions")
    target = await _get_user_by_telegram_id(session, payload.telegram_id)
    if target.id == workbook.owner_id:
        raise HTTPException(status_code=400, detail="The workbook owner cannot be reassigned")
    result = await session.execute(
        select(WorkbookMember).where(
            WorkbookMember.workbook_id == workbook_id, WorkbookMember.user_id == target.id
        )
    )
    member = result.scalar_one_or_none()
    old_role = member.role if member is not None else None
    if member is None:
        member = WorkbookMember(
            workbook_id=workbook_id,
            user_id=target.id,
            role=payload.role,
            granted_by_id=current_user.id,
        )
        session.add(member)
    else:
        member.role = payload.role
        member.granted_by_id = current_user.id
    await session.flush()
    session.add(
        AuditLog(
            user_id=current_user.id,
            action="permission_changed",
            entity_type="workbook_member",
            entity_id=member.id,
            old_value={"role": old_role} if old_role else None,
            new_value={"telegram_id": payload.telegram_id, "role": payload.role},
        )
    )
    await session.commit()
    return MemberResponse(telegram_id=target.telegram_id, role=member.role)


@router.get(
    "/workbooks/{workbook_id}/members",
    response_model=list[MemberResponse],
    tags=["permissions"],
)
async def list_workbook_members(
    workbook_id: int, current_user: CurrentUser, session: DbSession
) -> list[MemberResponse]:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    await _require_access(session, current_user, workbook_id, "manage_permissions")
    result = await session.execute(
        select(User.telegram_id, WorkbookMember.role)
        .join(WorkbookMember, WorkbookMember.user_id == User.id)
        .where(WorkbookMember.workbook_id == workbook_id)
        .order_by(User.telegram_id)
    )
    return [
        MemberResponse(telegram_id=telegram_id, role=role) for telegram_id, role in result.all()
    ]


@router.delete(
    "/workbooks/{workbook_id}/members/{telegram_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["permissions"],
)
async def revoke_workbook_member(
    workbook_id: int, telegram_id: int, current_user: CurrentUser, session: DbSession
) -> None:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    await _require_access(session, current_user, workbook_id, "manage_permissions")
    target = await _get_user_by_telegram_id(session, telegram_id)
    if target.id == workbook.owner_id:
        raise HTTPException(status_code=400, detail="The workbook owner cannot be removed")
    result = await session.execute(
        select(WorkbookMember).where(
            WorkbookMember.workbook_id == workbook_id, WorkbookMember.user_id == target.id
        )
    )
    member = result.scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Workbook member not found")
    session.add(
        AuditLog(
            user_id=current_user.id,
            action="permission_revoked",
            entity_type="workbook_member",
            entity_id=member.id,
            old_value={"telegram_id": telegram_id, "role": member.role},
        )
    )
    await session.delete(member)
    await session.commit()


@router.post(
    "/workbooks/{workbook_id}/quizzes",
    response_model=QuizResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["quizzes"],
)
async def create_quiz(
    workbook_id: int, payload: QuizCreate, current_user: CurrentUser, session: DbSession
) -> Quiz:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    await _require_access(session, current_user, workbook_id, "edit_quiz")
    quiz = Quiz(
        workbook_id=workbook.id,
        title=payload.title,
        description=payload.description,
        time_limit_seconds=payload.time_limit_seconds or 45,
    )
    session.add(quiz)
    await session.commit()
    await session.refresh(quiz)
    return quiz


@router.patch("/quizzes/{quiz_id}/time-limit", response_model=QuizResponse, tags=["quizzes"])
async def update_quiz_time(
    quiz_id: int,
    payload: QuizTimeUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> Quiz:
    quiz = await _get_quiz(session, quiz_id)
    await _require_access(session, current_user, quiz.workbook_id, "edit_quiz")
    quiz.time_limit_seconds = payload.time_limit_seconds
    await session.commit()
    await session.refresh(quiz)
    return quiz


@router.get("/workbooks/{workbook_id}/quizzes", response_model=list[QuizResponse], tags=["quizzes"])
async def list_quizzes(
    workbook_id: int, current_user: CurrentUser, session: DbSession
) -> list[Quiz]:
    workbook = await session.get(Workbook, workbook_id)
    if workbook is None:
        raise HTTPException(status_code=404, detail="Workbook not found")
    can_view_drafts = await _has_access(session, current_user, workbook_id, "view_workbook")
    query = select(Quiz).where(Quiz.workbook_id == workbook_id)
    if not can_view_drafts:
        query = query.where(Quiz.status == QuizStatus.PUBLISHED.value)
    result = await session.execute(query.order_by(Quiz.id))
    return list(result.scalars().all())


@router.get("/quizzes", response_model=list[QuizResponse], tags=["quizzes"])
async def list_available_quizzes(current_user: CurrentUser, session: DbSession) -> list[Quiz]:
    del current_user
    result = await session.execute(
        select(Quiz).where(Quiz.status == QuizStatus.PUBLISHED.value).order_by(Quiz.id)
    )
    return list(result.scalars().all())


@router.get("/quizzes/{quiz_id}", response_model=QuizResponse, tags=["quizzes"])
async def get_quiz(quiz_id: int, current_user: CurrentUser, session: DbSession) -> Quiz:
    quiz = await _get_quiz(session, quiz_id)
    if quiz.status != QuizStatus.PUBLISHED.value:
        await _require_access(session, current_user, quiz.workbook_id, "view_workbook")
    return quiz


@router.post(
    "/quizzes/{quiz_id}/submit-approval",
    response_model=QuizResponse,
    tags=["quizzes"],
)
@router.post("/quizzes/{quiz_id}/publish", response_model=QuizResponse, tags=["quizzes"])
async def submit_quiz_for_approval(
    quiz_id: int, current_user: CurrentUser, session: DbSession
) -> Quiz:
    quiz = await _get_quiz(session, quiz_id)
    await _require_access(session, current_user, quiz.workbook_id, "add_question")
    if quiz.status != QuizStatus.DRAFT.value:
        raise HTTPException(status_code=400, detail="Only draft quizzes can request approval")
    result = await session.execute(select(Question).where(Question.quiz_id == quiz_id))
    if not result.scalars().first():
        raise HTTPException(status_code=400, detail="A quiz needs at least one question")
    quiz.status = QuizStatus.PENDING_APPROVAL.value
    session.add(
        AuditLog(
            user_id=current_user.id,
            action="quiz_submitted_for_approval",
            entity_type="quiz",
            entity_id=quiz.id,
            new_value={"status": quiz.status},
        )
    )
    await session.commit()
    await session.refresh(quiz)
    return quiz


@router.post("/quizzes/{quiz_id}/approve", response_model=QuizResponse, tags=["quizzes"])
async def approve_quiz(quiz_id: int, current_user: CurrentUser, session: DbSession) -> Quiz:
    quiz = await _get_quiz(session, quiz_id)
    await _require_access(session, current_user, quiz.workbook_id, "manage_permissions")
    if quiz.status != QuizStatus.PENDING_APPROVAL.value:
        raise HTTPException(status_code=400, detail="Only pending quizzes can be approved")
    quiz.status = QuizStatus.PUBLISHED.value
    session.add(
        AuditLog(
            user_id=current_user.id,
            action="quiz_approved",
            entity_type="quiz",
            entity_id=quiz.id,
            new_value={"status": quiz.status},
        )
    )
    await session.commit()
    await session.refresh(quiz)
    return quiz


@router.post(
    "/quizzes/{quiz_id}/questions",
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["questions"],
)
async def add_question(
    quiz_id: int, payload: QuestionCreate, current_user: CurrentUser, session: DbSession
) -> Question:
    quiz = await _get_quiz(session, quiz_id)
    await _require_access(session, current_user, quiz.workbook_id, "add_question")
    if payload.correct_option >= len(payload.choices):
        raise HTTPException(status_code=422, detail="correct_option must point to a choice")
    result = await session.execute(select(Question).where(Question.quiz_id == quiz_id))
    question = Question(
        quiz_id=quiz_id,
        position=len(result.scalars().all()) + 1,
        prompt=payload.prompt,
        choices=payload.choices,
        correct_option=payload.correct_option,
    )
    session.add(question)
    await session.commit()
    await session.refresh(question)
    return question


@router.post(
    "/quizzes/{quiz_id}/questions/bulk",
    response_model=list[QuestionResponse],
    status_code=status.HTTP_201_CREATED,
    tags=["questions"],
)
async def add_questions_bulk(
    quiz_id: int,
    payload: BulkQuestionCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> list[Question]:
    quiz = await _get_quiz(session, quiz_id)
    await _require_access(session, current_user, quiz.workbook_id, "add_question")
    result = await session.execute(select(Question).where(Question.quiz_id == quiz_id))
    position = len(result.scalars().all()) + 1
    questions: list[Question] = []
    for item in payload.questions:
        if item.correct_option >= len(item.choices):
            raise HTTPException(status_code=422, detail="correct_option must point to a choice")
        question = Question(
            quiz_id=quiz_id,
            position=position,
            prompt=item.prompt,
            choices=item.choices,
            correct_option=item.correct_option,
        )
        questions.append(question)
        session.add(question)
        position += 1
    await session.commit()
    for question in questions:
        await session.refresh(question)
    return questions


@router.get(
    "/quizzes/{quiz_id}/questions", response_model=list[QuestionResponse], tags=["questions"]
)
async def list_questions(
    quiz_id: int, current_user: CurrentUser, session: DbSession
) -> list[Question]:
    quiz = await _get_quiz(session, quiz_id)
    if quiz.status != QuizStatus.PUBLISHED.value:
        await _require_access(session, current_user, quiz.workbook_id, "view_workbook")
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
async def start_attempt(
    quiz_id: int, payload: AttemptCreate, current_user: CurrentUser, session: DbSession
) -> QuizAttempt:
    quiz = await _get_quiz(session, quiz_id)
    if payload.telegram_user_id != current_user.telegram_id:
        raise HTTPException(status_code=403, detail="You can only start your own attempt")
    if quiz.status != QuizStatus.PUBLISHED.value:
        raise HTTPException(status_code=400, detail="Quiz is not published")
    attempts_result = await session.execute(
        select(QuizAttempt.attempt_number)
        .where(QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.attempt_number.desc())
    )
    last_attempt_number = attempts_result.scalars().first()
    attempt_number = (last_attempt_number or 0) + 1
    if quiz.max_attempts is not None and attempt_number > quiz.max_attempts:
        raise HTTPException(status_code=400, detail="Maximum quiz attempts reached")
    attempt = QuizAttempt(quiz_id=quiz.id, user_id=current_user.id, attempt_number=attempt_number)
    attempt.counts_for_score = attempt_number == 1
    session.add(attempt)
    await session.commit()
    await session.refresh(attempt)
    return attempt


@router.post("/attempts/{attempt_id}/answers/{question_id}", tags=["attempts"])
async def save_answer(
    attempt_id: int,
    question_id: int,
    payload: AnswerCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> dict[str, object]:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only update your own attempt")
    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=400, detail="Attempt is already completed")
    quiz = await _get_quiz(session, attempt.quiz_id)
    if _attempt_has_expired(attempt, quiz):
        attempt.status = AttemptStatus.TIMED_OUT.value
        attempt.completed_at = datetime.now(UTC)
        await session.commit()
        raise HTTPException(status_code=400, detail="The quiz time limit has expired")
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
        session.add(
            Answer(
                attempt_id=attempt_id,
                question_id=question_id,
                selected_option=payload.selected_option,
                is_correct=is_correct,
                answer_given=payload.selected_option,
                points_earned=question.points if is_correct else 0,
            )
        )
    else:
        answer.selected_option = payload.selected_option
        answer.is_correct = is_correct
        answer.answer_given = payload.selected_option
        answer.points_earned = question.points if is_correct else 0
    await session.commit()
    return {
        "status": "saved",
        "question_id": question_id,
        "is_correct": is_correct,
        "correct_option": question.correct_option,
    }


@router.post("/attempts/{attempt_id}/submit", response_model=AttemptResponse, tags=["attempts"])
async def submit_attempt(
    attempt_id: int, current_user: CurrentUser, session: DbSession
) -> QuizAttempt:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only submit your own attempt")
    if attempt.status == AttemptStatus.COMPLETED.value:
        return attempt
    quiz = await _get_quiz(session, attempt.quiz_id)
    timed_out = _attempt_has_expired(attempt, quiz)
    questions_result = await session.execute(
        select(Question).where(Question.quiz_id == attempt.quiz_id)
    )
    questions = list(questions_result.scalars().all())
    answers_result = await session.execute(select(Answer).where(Answer.attempt_id == attempt.id))
    answers = list(answers_result.scalars().all())
    max_points = sum(float(question.points or 0) for question in questions)
    total_points = sum(float(answer.points_earned or 0) for answer in answers)
    attempt.status = (
        AttemptStatus.TIMED_OUT.value if timed_out else AttemptStatus.COMPLETED.value
    )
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
async def get_attempt(
    attempt_id: int, current_user: CurrentUser, session: DbSession
) -> QuizAttempt:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.user_id != current_user.id and not _is_system_admin(current_user):
        raise HTTPException(status_code=403, detail="You can only view your own attempt")
    return attempt


api_router = router
