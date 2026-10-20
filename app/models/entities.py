"""Core persistence models for the first Telegram quiz workflow."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class WorkbookRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    EDITOR = "editor"
    CONTRIBUTOR = "contributor"
    VIEWER = "viewer"
    PARTICIPANT = "participant"


class QuizStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class WorkbookStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class QuizType(StrEnum):
    STANDARD = "standard"
    TIMED = "timed"
    PRACTICE = "practice"


class QuestionType(StrEnum):
    MCQ_SINGLE = "mcq_single"
    MCQ_MULTIPLE = "mcq_multiple"
    TRUE_FALSE = "true_false"
    FILL_BLANK = "fill_blank"
    MATCHING = "matching"
    ORDERING = "ordering"


class AttemptStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    TIMED_OUT = "timed_out"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(255))
    last_name: Mapped[str | None] = mapped_column(String(255))
    language_code: Mapped[str] = mapped_column(String(10), default="en")
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    owned_workbooks: Mapped[list[Workbook]] = relationship(back_populates="owner")
    memberships: Mapped[list[WorkbookMember]] = relationship(
        back_populates="user", foreign_keys="WorkbookMember.user_id"
    )
    attempts: Mapped[list[QuizAttempt]] = relationship(back_populates="user")


class Workbook(TimestampMixin, Base):
    __tablename__ = "workbooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    share_code: Mapped[str | None] = mapped_column(String(16), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default=WorkbookStatus.ACTIVE.value, index=True)

    owner: Mapped[User] = relationship(back_populates="owned_workbooks")
    members: Mapped[list[WorkbookMember]] = relationship(
        back_populates="workbook", cascade="all, delete-orphan"
    )
    quizzes: Mapped[list[Quiz]] = relationship(
        back_populates="workbook", cascade="all, delete-orphan"
    )


class WorkbookMember(TimestampMixin, Base):
    __tablename__ = "workbook_members"
    __table_args__ = (UniqueConstraint("workbook_id", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workbook_id: Mapped[int] = mapped_column(ForeignKey("workbooks.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    role: Mapped[str] = mapped_column(String(32), default=WorkbookRole.PARTICIPANT.value)
    granted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    workbook: Mapped[Workbook] = relationship(back_populates="members")
    user: Mapped[User] = relationship(back_populates="memberships", foreign_keys=[user_id])


class Quiz(TimestampMixin, Base):
    __tablename__ = "quizzes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workbook_id: Mapped[int] = mapped_column(ForeignKey("workbooks.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default=QuizStatus.DRAFT.value)
    quiz_type: Mapped[str] = mapped_column(String(32), default=QuizType.STANDARD.value)
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer, default=45)
    shuffle_questions: Mapped[bool] = mapped_column(Boolean, default=False)
    shuffle_options: Mapped[bool] = mapped_column(Boolean, default=False)
    show_correct_after: Mapped[bool] = mapped_column(Boolean, default=True)
    max_attempts: Mapped[int | None] = mapped_column(Integer, default=None)
    passing_score: Mapped[float] = mapped_column(Numeric(5, 2), default=70.00)

    workbook: Mapped[Workbook] = relationship(back_populates="quizzes")
    questions: Mapped[list[Question]] = relationship(
        back_populates="quiz", cascade="all, delete-orphan", order_by="Question.position"
    )
    attempts: Mapped[list[QuizAttempt]] = relationship(back_populates="quiz")


class Question(TimestampMixin, Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    prompt: Mapped[str] = mapped_column(Text)
    choices: Mapped[list[str]] = mapped_column(JSON)
    correct_option: Mapped[int] = mapped_column(Integer)
    question_type: Mapped[str] = mapped_column(String(32), default=QuestionType.MCQ_SINGLE.value)
    correct_answer: Mapped[object | None] = mapped_column(JSON)
    explanation: Mapped[str | None] = mapped_column(Text)
    points: Mapped[float] = mapped_column(Numeric(5, 2), default=1.00)
    media_url: Mapped[str | None] = mapped_column(String(500))
    reference_verse: Mapped[str | None] = mapped_column(String(100))

    quiz: Mapped[Quiz] = relationship(back_populates="questions")
    answers: Mapped[list[Answer]] = relationship(back_populates="question")


class QuizAttempt(TimestampMixin, Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), default=AttemptStatus.IN_PROGRESS.value)
    score: Mapped[int | None] = mapped_column(Integer)
    total_questions: Mapped[int | None] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    total_points: Mapped[float | None] = mapped_column(Numeric(8, 2))
    max_points: Mapped[float | None] = mapped_column(Numeric(8, 2))
    score_percent: Mapped[float | None] = mapped_column(Numeric(5, 2))
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    counts_for_score: Mapped[bool] = mapped_column(Boolean, default=True)

    quiz: Mapped[Quiz] = relationship(back_populates="attempts")
    user: Mapped[User] = relationship(back_populates="attempts")
    answers: Mapped[list[Answer]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan"
    )


class Answer(TimestampMixin, Base):
    __tablename__ = "responses"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("quiz_attempts.id"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    selected_option: Mapped[int] = mapped_column(Integer)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    answer_given: Mapped[object | None] = mapped_column(JSON)
    points_earned: Mapped[float] = mapped_column(Numeric(8, 2), default=0.00)
    time_taken_seconds: Mapped[int | None] = mapped_column(Integer)
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    attempt: Mapped[QuizAttempt] = relationship(back_populates="answers")
    question: Mapped[Question] = relationship(back_populates="answers")


class RankingConfig(TimestampMixin, Base):
    __tablename__ = "ranking_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workbook_id: Mapped[int] = mapped_column(ForeignKey("workbooks.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    accuracy_weight: Mapped[float] = mapped_column(Numeric(3, 2), default=0.50)
    consistency_weight: Mapped[float] = mapped_column(Numeric(3, 2), default=0.30)
    speed_weight: Mapped[float] = mapped_column(Numeric(3, 2), default=0.20)
    participation_weight: Mapped[float] = mapped_column(Numeric(3, 2), default=0.00)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(50), index=True)
    entity_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[int | None] = mapped_column(Integer)
    old_value: Mapped[object | None] = mapped_column(JSON)
    new_value: Mapped[object | None] = mapped_column(JSON)
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class BibleVerse(Base):
    __tablename__ = "bible_verses"
    __table_args__ = (UniqueConstraint("book", "chapter", "verse", "translation"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book: Mapped[str] = mapped_column(String(50), index=True)
    book_abbr: Mapped[str] = mapped_column(String(10), index=True)
    chapter: Mapped[int] = mapped_column(Integer)
    verse: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    translation: Mapped[str] = mapped_column(String(20), default="AMH", index=True)
