from __future__ import annotations

from pydantic import BaseModel, Field


class ExplanationOutput(BaseModel):
    explanation_id: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    summary: str
    steps: list[str]
    mistake_analysis: str
    next_action: str
    degraded: bool = False

