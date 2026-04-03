from __future__ import annotations

from pydantic import BaseModel, Field


class WritingAssessmentSubmitRequest(BaseModel):
    question_id: str
    submission_text: str = Field(min_length=1)
    source: str = Field(default="manual_submit")
    idempotency_key: str | None = Field(default=None, max_length=128)


class AssessmentSubmitResponse(BaseModel):
    assessment_id: str
    status: str


class AssessmentResultResponse(BaseModel):
    assessment_id: str
    status: str
    score_band: float | None = None
    confidence: float | None = None
    dimensions: dict[str, float] | None = None
    issues: list[str] = Field(default_factory=list)
    revision_suggestions: list[str] = Field(default_factory=list)
    needs_review: bool = False
    result_version: int = 1
