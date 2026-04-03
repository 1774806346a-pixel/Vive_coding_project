from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class FeedbackTargetType(str, Enum):
    EXPLANATION = "explanation"
    WRITING_ASSESSMENT = "writing_assessment"
    TRANSLATION_ASSESSMENT = "translation_assessment"


class FeedbackType(str, Enum):
    INCORRECT_SCORE = "incorrect_score"
    WRONG_EXPLANATION = "wrong_explanation"
    UNSAFE_OUTPUT = "unsafe_output"
    OTHER = "other"


class FeedbackSubmitRequest(BaseModel):
    target_type: FeedbackTargetType
    target_id: str
    feedback_type: FeedbackType
    comment: str | None = Field(default=None, max_length=1000)


class FeedbackSubmitResponse(BaseModel):
    feedback_id: str
    status: str = "queued_for_review"

