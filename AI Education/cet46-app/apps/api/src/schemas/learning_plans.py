from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from src.schemas.common import ExamType


class LearningPlanStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class LearningPlanTask(BaseModel):
    day: int = Field(ge=1, le=7)
    task_type: str
    duration_minutes: int = Field(ge=5, le=180)


class LearningPlanWeek(BaseModel):
    week_index: int = Field(ge=1, le=4)
    focus: str
    tasks: list[LearningPlanTask]


class GenerateLearningPlanRequest(BaseModel):
    exam_type: ExamType
    daily_minutes: int = Field(ge=10, le=240)
    weakness_tags: list[str] = Field(default_factory=list)


class LearningPlanResponse(BaseModel):
    plan_id: str
    status: LearningPlanStatus
    plan_version: int
    weeks: list[LearningPlanWeek]
    updated_at: datetime

