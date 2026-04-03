from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Role(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class ExamType(str, Enum):
    CET4 = "cet4"
    CET6 = "cet6"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionType(str, Enum):
    READING = "reading"
    LISTENING = "listening"
    WRITING = "writing"
    TRANSLATION = "translation"
    VOCAB = "vocab"


class Paging(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)
    total: int = Field(default=0, ge=0)


class BaseTimestamped(BaseModel):
    created_at: datetime
    updated_at: datetime

