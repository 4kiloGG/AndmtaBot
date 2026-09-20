"""Database model package."""

from __future__ import annotations

from app.models.entities import (
    Answer,
    AuditLog,
    BibleVerse,
    Question,
    Quiz,
    QuizAttempt,
    RankingConfig,
    User,
    Workbook,
    WorkbookMember,
)


def import_models() -> None:
    """Import models so SQLAlchemy registers every table with Base.metadata."""
    # Keep imports explicit and discoverable for the initial schema.
    _ = (
        Answer,
        AuditLog,
        BibleVerse,
        Question,
        Quiz,
        QuizAttempt,
        RankingConfig,
        User,
        Workbook,
        WorkbookMember,
    )


__all__ = [
    "Answer",
    "AuditLog",
    "BibleVerse",
    "Question",
    "Quiz",
    "QuizAttempt",
    "RankingConfig",
    "User",
    "Workbook",
    "WorkbookMember",
    "import_models",
]
