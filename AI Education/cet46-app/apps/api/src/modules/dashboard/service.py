from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.learning_plan import LearningPlan
from models.question import Question
from models.question_attempt import QuestionAttempt
from src.schemas.dashboard import WeeklySummaryResponse


class DashboardService:
    def weekly_summary(self, db: Session, *, user_id: str) -> WeeklySummaryResponse:
        resolved_user_id = int(user_id)
        today = datetime.now(UTC).date()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        week_start_dt = datetime.combine(week_start, datetime.min.time(), tzinfo=UTC)
        week_end_dt = datetime.combine(week_end + timedelta(days=1), datetime.min.time(), tzinfo=UTC)

        active_plan = db.scalar(
            select(LearningPlan)
            .where(
                LearningPlan.user_id == resolved_user_id,
                LearningPlan.status == "ACTIVE",
            )
            .order_by(LearningPlan.plan_version.desc())
            .limit(1)
        )
        weekly_attempts = list(
            db.scalars(
                select(QuestionAttempt).where(
                    QuestionAttempt.user_id == resolved_user_id,
                    QuestionAttempt.created_at >= week_start_dt,
                    QuestionAttempt.created_at < week_end_dt,
                )
            )
        )
        completed_tasks = db.scalar(
            select(func.count(QuestionAttempt.id)).where(
                QuestionAttempt.user_id == resolved_user_id,
                QuestionAttempt.created_at >= week_start_dt,
                QuestionAttempt.created_at < week_end_dt,
            )
        ) or 0
        correct_tasks = db.scalar(
            select(func.count(QuestionAttempt.id)).where(
                QuestionAttempt.user_id == resolved_user_id,
                QuestionAttempt.is_correct.is_(True),
                QuestionAttempt.created_at >= week_start_dt,
                QuestionAttempt.created_at < week_end_dt,
            )
        ) or 0

        planned_tasks = 3
        if active_plan:
            planned_tasks = max(1, len(active_plan.plan_json.get("weeks", [{}])[0].get("tasks", [])))

        incorrect_attempt_ids = [attempt.id for attempt in weekly_attempts if not attempt.is_correct]
        weakness_counter: Counter[str] = Counter()
        if incorrect_attempt_ids:
            rows = db.execute(
                select(Question.question_type)
                .join(QuestionAttempt, QuestionAttempt.question_id == Question.id)
                .where(QuestionAttempt.id.in_(incorrect_attempt_ids))
            ).all()
            weakness_counter.update(str(row[0]).lower() for row in rows)

        fallback_tags: list[str] = []
        if active_plan:
            for week in active_plan.plan_json.get("weeks", []):
                for task in week.get("tasks", []):
                    tag = str(task.get("task_type", "")).lower()
                    if tag and tag not in fallback_tags:
                        fallback_tags.append(tag)

        weakness_tags = list(weakness_counter.keys())
        for tag in fallback_tags:
            if tag not in weakness_tags:
                weakness_tags.append(tag)
        if not weakness_tags:
            weakness_tags = ["reading"]

        completion_rate = min(1.0, completed_tasks / planned_tasks) if completed_tasks else 0.0
        accuracy_trend = (correct_tasks / completed_tasks) if completed_tasks else 0.0
        focus_text = ", ".join(weakness_tags[:2])
        ai_summary = (
            f"This week you completed {completed_tasks} tasks with {accuracy_trend:.0%} accuracy. "
            f"Priority next: {focus_text}."
        )

        return WeeklySummaryResponse(
            week_range=f"{week_start.isoformat()}/{week_end.isoformat()}",
            completed_tasks=completed_tasks,
            completion_rate=completion_rate,
            accuracy_trend=accuracy_trend,
            weakness_tags=weakness_tags[:3],
            ai_summary=ai_summary,
            ai_summary_degraded=False,
        )


dashboard_service = DashboardService()
