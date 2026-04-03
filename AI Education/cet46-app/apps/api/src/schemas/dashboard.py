from __future__ import annotations

from pydantic import BaseModel


class WeeklySummaryResponse(BaseModel):
    week_range: str
    completed_tasks: int
    completion_rate: float
    accuracy_trend: float
    weakness_tags: list[str]
    ai_summary: str | None = None
    ai_summary_degraded: bool = False

