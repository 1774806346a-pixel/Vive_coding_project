from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskType(str, Enum):
    PLAN_GENERATE = "plan_generate"
    QUESTION_EXPLANATION = "question_explanation"
    WRITING_SCORE = "writing_score"
    TRANSLATION_SCORE = "translation_score"
    WEEKLY_SUMMARY = "weekly_summary"


class OrchestrationStatus(str, Enum):
    COMPLETED = "completed"
    REVIEW_REQUIRED = "review_required"
    FAILED = "failed"
    DEGRADED = "degraded"


@dataclass(slots=True)
class RoutingDecision:
    task_type: TaskType
    route_name: str
    primary_model: str
    fallback_model: str | None
    requires_retrieval: bool = False
    is_async: bool = False
    review_required_threshold: float = 0.7


@dataclass(slots=True)
class AIExecutionTrace:
    trace_id: str
    task_type: TaskType
    agent_role: str
    prompt_version: str
    model_route: str
    provider_model: str
    retrieval_version: str | None = None
    latency_ms: int = 0
    confidence: float | None = None
    fallback_used: bool = False
    reasons: list[str] = field(default_factory=list)


@dataclass(slots=True)
class OrchestrationResult:
    status: OrchestrationStatus
    output: dict[str, Any]
    trace: AIExecutionTrace
    retryable: bool = False

