"""Database model package."""

from __future__ import annotations

from app.models.entities import (
    Answer,
    Question,
    Quiz,
    QuizAttempt,
    User,
    Workbook,
    WorkbookMember,
)


def import_models() -> None:
    """Import models so SQLAlchemy registers every table with Base.metadata."""
    # Keep imports explicit and discoverable for the initial schema.
    _ = (Answer, Question, Quiz, QuizAttempt, User, Workbook, WorkbookMember)


__all__ = [
    "Answer",
    "Question",
    "Quiz",
    "QuizAttempt",
    "User",
    "Workbook",
    "WorkbookMember",
    "import_models",
]
