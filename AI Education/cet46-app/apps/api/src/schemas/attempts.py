from __future__ import annotations

from pydantic import BaseModel, Field


class SubmitAttemptRequest(BaseModel):
    question_id: str
    user_answer: str
    elapsed_seconds: int = Field(ge=1, le=7200)


class SubmitAttemptResponse(BaseModel):
    attempt_id: str
    question_subtype: str
    is_correct: bool
    correct_answer: str
    mistake_tag: str
    mistake_book_added: bool
    score: float | None = None
    covered_key_points: list[str] = Field(default_factory=list)
    missed_key_points: list[str] = Field(default_factory=list)
    expected_key_points: list[str] = Field(default_factory=list)
