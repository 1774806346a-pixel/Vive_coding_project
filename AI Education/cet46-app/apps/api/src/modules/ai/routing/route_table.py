from __future__ import annotations

from dataclasses import dataclass

from ..types import RoutingDecision, TaskType


@dataclass(frozen=True, slots=True)
class RouteConfig:
    route_name: str
    primary_model: str
    fallback_model: str | None
    requires_retrieval: bool
    is_async: bool
    review_required_threshold: float


ROUTE_TABLE: dict[TaskType, RouteConfig] = {
    TaskType.PLAN_GENERATE: RouteConfig(
        route_name="planner_low_cost",
        primary_model="gpt-4o-mini",
        fallback_model="gpt-4o",
        requires_retrieval=False,
        is_async=False,
        review_required_threshold=0.65,
    ),
    TaskType.QUESTION_EXPLANATION: RouteConfig(
        route_name="explanation_rag",
        primary_model="gpt-4o-mini",
        fallback_model="gpt-4o",
        requires_retrieval=True,
        is_async=False,
        review_required_threshold=0.7,
    ),
    TaskType.WRITING_SCORE: RouteConfig(
        route_name="writing_score_high_quality",
        primary_model="gpt-4o",
        fallback_model="gpt-4o-mini",
        requires_retrieval=False,
        is_async=True,
        review_required_threshold=0.7,
    ),
    TaskType.TRANSLATION_SCORE: RouteConfig(
        route_name="translation_score_high_quality",
        primary_model="gpt-4o",
        fallback_model="gpt-4o-mini",
        requires_retrieval=False,
        is_async=True,
        review_required_threshold=0.7,
    ),
    TaskType.WEEKLY_SUMMARY: RouteConfig(
        route_name="weekly_summary_low_cost",
        primary_model="gpt-4o-mini",
        fallback_model=None,
        requires_retrieval=False,
        is_async=True,
        review_required_threshold=0.65,
    ),
}


def get_routing_decision(task_type: TaskType) -> RoutingDecision:
    config = ROUTE_TABLE[task_type]
    return RoutingDecision(
        task_type=task_type,
        route_name=config.route_name,
        primary_model=config.primary_model,
        fallback_model=config.fallback_model,
        requires_retrieval=config.requires_retrieval,
        is_async=config.is_async,
        review_required_threshold=config.review_required_threshold,
    )

