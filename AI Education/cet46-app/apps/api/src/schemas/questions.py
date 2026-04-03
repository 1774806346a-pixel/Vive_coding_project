from __future__ import annotations

from pydantic import BaseModel, Field

from src.schemas.common import Difficulty, ExamType, Paging, QuestionType


class QuestionItem(BaseModel):
    question_id: str
    exam_type: ExamType
    question_type: QuestionType
    question_subtype: str
    difficulty: Difficulty
    passage: str | None = None
    stem: str
    options: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)


class QuestionsQuery(BaseModel):
    exam_type: ExamType
    question_type: QuestionType
    difficulty: Difficulty
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)


class QuestionsListResponse(BaseModel):
    items: list[QuestionItem]
    page: int
    page_size: int
    total: int
