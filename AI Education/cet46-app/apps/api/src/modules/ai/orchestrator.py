from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Protocol

from .agents import get_agent_for_task
from .evaluators.quality_gate import EvaluationStatus, QualityDecision, QualityGate
from .prompt_registry import PromptRegistry
from .routing.route_table import get_routing_decision
from .types import AIExecutionTrace, OrchestrationResult, OrchestrationStatus, TaskType


class LLMGateway(Protocol):
    async def generate(
        self,
        *,
        model: str,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ...


class RetrievalGateway(Protocol):
    async def retrieve(self, *, task_type: TaskType, payload: dict[str, Any]) -> dict[str, Any]:
        ...


class SafetyGateway(Protocol):
    def review_input(self, *, task_type: TaskType, payload: dict[str, Any]) -> tuple[str, list[str]]:
        ...

    def review_output(self, *, task_type: TaskType, output: dict[str, Any]) -> tuple[str, list[str]]:
        ...


@dataclass(slots=True)
class AIOrchestratorDeps:
    llm_gateway: LLMGateway
    retrieval_gateway: RetrievalGateway
    safety_gateway: SafetyGateway
    prompt_registry: PromptRegistry
    quality_gate: QualityGate


class AIOrchestrator:
    def __init__(self, deps: AIOrchestratorDeps) -> None:
        self.deps = deps

    async def run(
        self,
        *,
        task_type: TaskType,
        payload: dict[str, Any],
        trace_id: str,
        prompt_version: str | None = None,
    ) -> OrchestrationResult:
        started = time.perf_counter()
        routing = get_routing_decision(task_type)
        prompt = self.deps.prompt_registry.resolve(task_type, prompt_version)
        agent_role = get_agent_for_task(task_type).value

        input_action, input_reasons = self.deps.safety_gateway.review_input(
            task_type=task_type, payload=payload
        )
        if input_action == "block":
            trace = AIExecutionTrace(
                trace_id=trace_id,
                task_type=task_type,
                agent_role=agent_role,
                prompt_version=prompt.prompt_version,
                model_route=routing.route_name,
                provider_model=routing.primary_model,
                latency_ms=int((time.perf_counter() - started) * 1000),
                reasons=input_reasons,
            )
            return OrchestrationResult(
                status=OrchestrationStatus.FAILED,
                output={"error": "blocked_by_safety"},
                trace=trace,
                retryable=False,
            )

        retrieval_context: dict[str, Any] | None = None
        retrieval_version: str | None = None
        if routing.requires_retrieval:
            retrieval_context = await self.deps.retrieval_gateway.retrieve(
                task_type=task_type, payload=payload
            )
            retrieval_version = str(retrieval_context.get("retrieval_version")) if retrieval_context else None

        output, provider_model, fallback_used = await self._generate_with_fallback(
            task_type=task_type,
            payload=payload,
            prompt_version=prompt.prompt_version,
            routing_primary_model=routing.primary_model,
            routing_fallback_model=routing.fallback_model,
            context=retrieval_context,
        )

        output_action, output_reasons = self.deps.safety_gateway.review_output(
            task_type=task_type, output=output
        )
        if output_action == "block":
            output = {"error": "blocked_output", "needs_review": True}

        quality = self.deps.quality_gate.evaluate(task_type, output)
        status = self._map_status(quality, output_action)
        reasons = input_reasons + output_reasons + quality.reasons
        confidence = quality.confidence if quality.confidence is not None else output.get("confidence")

        trace = AIExecutionTrace(
            trace_id=trace_id,
            task_type=task_type,
            agent_role=agent_role,
            prompt_version=prompt.prompt_version,
            model_route=routing.route_name,
            provider_model=provider_model,
            retrieval_version=retrieval_version,
            latency_ms=int((time.perf_counter() - started) * 1000),
            confidence=confidence,
            fallback_used=fallback_used,
            reasons=reasons,
        )
        return OrchestrationResult(
            status=status,
            output=output,
            trace=trace,
            retryable=quality.retryable,
        )

    async def _generate_with_fallback(
        self,
        *,
        task_type: TaskType,
        payload: dict[str, Any],
        prompt_version: str,
        routing_primary_model: str,
        routing_fallback_model: str | None,
        context: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], str, bool]:
        try:
            output = await self.deps.llm_gateway.generate(
                model=routing_primary_model,
                task_type=task_type,
                prompt_version=prompt_version,
                payload=payload,
                context=context,
            )
            return output, routing_primary_model, False
        except Exception:
            if not routing_fallback_model:
                raise
            output = await self.deps.llm_gateway.generate(
                model=routing_fallback_model,
                task_type=task_type,
                prompt_version=prompt_version,
                payload=payload,
                context=context,
            )
            output["degraded"] = True
            return output, routing_fallback_model, True

    @staticmethod
    def _map_status(quality: QualityDecision, output_action: str) -> OrchestrationStatus:
        if quality.status == EvaluationStatus.FAILED:
            return OrchestrationStatus.FAILED
        if quality.status == EvaluationStatus.REVIEW_REQUIRED:
            return OrchestrationStatus.REVIEW_REQUIRED
        if output_action == "rewrite":
            return OrchestrationStatus.DEGRADED
        return OrchestrationStatus.COMPLETED

