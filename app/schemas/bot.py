"""Request and response schemas for the basic Telegram quiz workflow."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    telegram_id: int
    username: str | None = None
    first_name: str = Field(min_length=1, max_length=255)


class UserResponse(UserCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class CommandResponse(BaseModel):
    name: str
    description: str


class WorkbookCreate(BaseModel):
    owner_telegram_id: int
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None


class WorkbookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    title: str
    description: str | None


class QuizCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    time_limit_seconds: int = Field(default=45, gt=0)


class QuizTimeUpdate(BaseModel):
    time_limit_seconds: int | None = Field(default=None, gt=0)


class QuizResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workbook_id: int
    title: str
    description: str | None
    status: str
    time_limit_seconds: int | None


class QuestionCreate(BaseModel):
    prompt: str = Field(min_length=1)
    choices: list[str] = Field(min_length=2)
    correct_option: int = Field(ge=0)


class BulkQuestionCreate(BaseModel):
    questions: list[QuestionCreate] = Field(min_length=1)


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quiz_id: int
    position: int
    prompt: str
    choices: list[str]


class AttemptCreate(BaseModel):
    telegram_user_id: int


class AnswerCreate(BaseModel):
    selected_option: int = Field(ge=0)


class AdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    telegram_id: int
    username: str | None
    first_name: str
    is_admin: bool


class MemberGrant(BaseModel):
    telegram_id: int
    role: Literal["admin", "editor", "contributor", "viewer", "participant"]


class MemberResponse(BaseModel):
    telegram_id: int
    role: str


class AttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quiz_id: int
    user_id: int
    status: str
    score: int | None
    total_questions: int | None
    started_at: datetime
    completed_at: datetime | None
    counts_for_score: bool
