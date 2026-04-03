from __future__ import annotations

from pydantic import BaseModel, Field


class ExplanationRequest(BaseModel):
    attempt_id: str
    question_id: str
    mode: str = Field(default="step_by_step")
    follow_up_question: str | None = Field(default=None, max_length=500)


class ExplanationResponse(BaseModel):
    explanation_id: str
    confidence: float
    summary: str
    steps: list[str]
    mistake_analysis: str
    next_action: str
    degraded: bool = False
