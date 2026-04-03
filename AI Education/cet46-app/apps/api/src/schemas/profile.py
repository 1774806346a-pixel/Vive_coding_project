from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from src.schemas.common import ExamType


class ProfileGoalUpsertRequest(BaseModel):
    exam_type: ExamType
    target_score: int = Field(ge=425, le=710)
    exam_date: date
    daily_minutes: int = Field(ge=10, le=240)


class ProfileGoalUpsertResponse(BaseModel):
    profile_id: str
    updated_at: datetime

