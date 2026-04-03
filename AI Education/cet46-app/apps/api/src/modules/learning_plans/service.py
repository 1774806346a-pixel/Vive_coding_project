from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from models.enums import LearningPlanStatus as DBLearningPlanStatus
from models.learning_plan import LearningPlan
from src.schemas.learning_plans import (
    GenerateLearningPlanRequest,
    LearningPlanResponse,
    LearningPlanStatus,
    LearningPlanTask,
    LearningPlanWeek,
)


DEFAULT_WEAKNESS_ORDER: dict[str, list[str]] = {
    "cet4": ["reading", "writing", "vocab", "listening"],
    "cet6": ["writing", "translation", "reading", "listening", "vocab"],
}


def _normalize_weakness_tags(exam_type: str, weakness_tags: list[str]) -> list[str]:
    ordered: list[str] = []
    for tag in [*weakness_tags, *DEFAULT_WEAKNESS_ORDER.get(exam_type, [])]:
        normalized = tag.strip().lower()
        if normalized and normalized not in ordered:
            ordered.append(normalized)
    return ordered


def _split_minutes(total_minutes: int, parts: int) -> list[int]:
    weights = [0.55, 0.45] if parts == 2 else [0.45, 0.35, 0.20]
    minimum = 10
    durations = [max(minimum, int(total_minutes * weight)) for weight in weights[:parts]]
    while sum(durations) > total_minutes:
        for index in range(len(durations) - 1, -1, -1):
            if durations[index] > minimum and sum(durations) > total_minutes:
                durations[index] -= 1
    while sum(durations) < total_minutes:
        durations[0] += 1
    return durations


class LearningPlansService:
    def generate_plan(self, db: Session, *, user_id: str, payload: GenerateLearningPlanRequest) -> LearningPlanResponse:
        resolved_user_id = int(user_id)
        version = (
            db.scalar(
                select(LearningPlan.plan_version)
                .where(LearningPlan.user_id == resolved_user_id)
                .order_by(LearningPlan.plan_version.desc())
                .limit(1)
            )
            or 0
        ) + 1

        weakness_order = _normalize_weakness_tags(payload.exam_type.value, payload.weakness_tags)
        task_slots = 2 if payload.daily_minutes < 35 else 3
        durations = _split_minutes(payload.daily_minutes, task_slots)
        weeks: list[LearningPlanWeek] = []
        for week in range(1, 5):
            primary = weakness_order[(week - 1) % len(weakness_order)]
            secondary = weakness_order[week % len(weakness_order)]
            week_tasks = [
                LearningPlanTask(day=1, task_type=primary, duration_minutes=durations[0]),
                LearningPlanTask(day=3, task_type=secondary, duration_minutes=durations[1]),
            ]
            if task_slots == 3:
                week_tasks.append(
                    LearningPlanTask(day=5, task_type=primary, duration_minutes=durations[2])
                )
            weeks.append(
                LearningPlanWeek(
                    week_index=week,
                    focus=f"Week {week}: prioritize {primary} with {secondary} support",
                    tasks=week_tasks,
                )
            )

        db.execute(
            update(LearningPlan)
            .where(
                LearningPlan.user_id == resolved_user_id,
                LearningPlan.status == DBLearningPlanStatus.ACTIVE,
            )
            .values(status=DBLearningPlanStatus.ARCHIVED)
        )

        plan_model = LearningPlan(
            id=(db.scalar(select(func.max(LearningPlan.id))) or 0) + 1,
            tenant_id=0,
            user_id=resolved_user_id,
            plan_version=version,
            status=DBLearningPlanStatus.ACTIVE,
            plan_json={
                "weeks": [
                    {
                        "week_index": week.week_index,
                        "focus": week.focus,
                        "tasks": [task.model_dump() for task in week.tasks],
                    }
                    for week in weeks
                ]
            },
            generated_by="ai",
        )
        db.add(plan_model)
        db.commit()
        db.refresh(plan_model)
        return self._to_schema(plan_model)

    def current_plan(self, db: Session, *, user_id: str) -> LearningPlanResponse | None:
        plan = db.scalar(
            select(LearningPlan)
            .where(
                LearningPlan.user_id == int(user_id),
                LearningPlan.status == DBLearningPlanStatus.ACTIVE,
            )
            .order_by(LearningPlan.plan_version.desc())
            .limit(1)
        )
        return self._to_schema(plan) if plan else None

    @staticmethod
    def _to_schema(plan: LearningPlan) -> LearningPlanResponse:
        weeks = [
            LearningPlanWeek(
                week_index=week["week_index"],
                focus=week["focus"],
                tasks=[LearningPlanTask(**task) for task in week["tasks"]],
            )
            for week in plan.plan_json.get("weeks", [])
        ]
        return LearningPlanResponse(
            plan_id=str(plan.id),
            status=LearningPlanStatus(plan.status.value),
            plan_version=plan.plan_version,
            weeks=weeks,
            updated_at=plan.updated_at or datetime.now(timezone.utc),
        )


learning_plans_service = LearningPlansService()
