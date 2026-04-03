from __future__ import annotations

from pydantic import BaseModel, Field


class AssessmentDimensions(BaseModel):
    content: float | None = None
    structure: float | None = None
    grammar: float | None = None
    vocabulary: float | None = None


class AssessmentOutput(BaseModel):
    assessment_id: str | None = None
    status: str
    score_band: float | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    dimensions: AssessmentDimensions | None = None
    strengths: list[str] = []
    issues: list[str] = []
    revision_suggestions: list[str] = []
    needs_review: bool = False
    result_version: int | None = None

