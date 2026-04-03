from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from modules.ai.types import OrchestrationStatus, TaskType
from modules.ai.orchestrator import AIOrchestrator


class AssessmentRepository(Protocol):
    async def mark_running(self, assessment_id: str) -> None:
        ...

    async def save_result(
        self,
        assessment_id: str,
        *,
        status: str,
        output: dict[str, Any],
        confidence: float | None,
        prompt_version: str,
        model_route: str,
        fallback_used: bool,
        reasons: list[str],
    ) -> None:
        ...


class BadcaseSink(Protocol):
    async def record(self, category: str, payload: dict[str, Any]) -> None:
        ...


@dataclass(slots=True)
class AssessmentTask:
    assessment_id: str
    task_type: TaskType
    payload: dict[str, Any]
    trace_id: str
    prompt_version: str | None = None


class AssessmentWorker:
    """Async worker for writing/translation scoring."""

    def __init__(
        self,
        *,
        orchestrator: AIOrchestrator,
        repository: AssessmentRepository,
        badcase_sink: BadcaseSink,
    ) -> None:
        self.orchestrator = orchestrator
        self.repository = repository
        self.badcase_sink = badcase_sink

    async def process(self, task: AssessmentTask) -> dict[str, Any]:
        await self.repository.mark_running(task.assessment_id)
        result = await self.orchestrator.run(
            task_type=task.task_type,
            payload=task.payload,
            trace_id=task.trace_id,
            prompt_version=task.prompt_version,
        )

        await self.repository.save_result(
            task.assessment_id,
            status=result.status.value,
            output=result.output,
            confidence=result.trace.confidence,
            prompt_version=result.trace.prompt_version,
            model_route=result.trace.model_route,
            fallback_used=result.trace.fallback_used,
            reasons=result.trace.reasons,
        )

        if result.status in (OrchestrationStatus.REVIEW_REQUIRED, OrchestrationStatus.FAILED):
            await self.badcase_sink.record(
                "assessment_quality_issue",
                {
                    "assessment_id": task.assessment_id,
                    "task_type": task.task_type.value,
                    "status": result.status.value,
                    "trace_id": task.trace_id,
                    "prompt_version": result.trace.prompt_version,
                    "model_route": result.trace.model_route,
                    "reasons": result.trace.reasons,
                },
            )

        return {
            "assessment_id": task.assessment_id,
            "status": result.status.value,
            "retryable": result.retryable,
        }
