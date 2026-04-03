from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
from typing import Any

from infra.llm.local_qwen_adapter import LocalQwenAdapter
from infra.llm.transformers_qwen_adapter import TransformersQwenAdapter
from infra.llm.model_gateway import ModelGateway
from infra.moderation.safety_service import SafetyService
from infra.retrieval.retrieval_service import RetrievalResult, RetrievalService
from modules.ai.evaluators.quality_gate import QualityGate
from modules.ai.orchestrator import AIOrchestrator, AIOrchestratorDeps
from modules.ai.prompt_registry import PromptRegistry
from modules.ai.types import TaskType


class StaticAdapter:
    async def generate(
        self,
        *,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if task_type == TaskType.QUESTION_EXPLANATION:
            question_id = payload.get("question_id", "question")
            return {
                "summary": f"Question {question_id} tests constraint tracking before answer selection.",
                "steps": [
                    "Read the stem and locate the limiting phrase.",
                    "Compare each option against the constraint.",
                    "Eliminate distractors that partially match but violate the condition.",
                ],
                "mistake_analysis": "The previous answer ignored the strongest limiting clue.",
                "next_action": "Retry 3 questions with similar constraint-heavy stems.",
                "confidence": 0.83,
            }
        if task_type in (TaskType.WRITING_SCORE, TaskType.TRANSLATION_SCORE):
            text = str(payload.get("submission_text", ""))
            word_count = max(1, len(text.split()))
            return {
                "score_band": 11.5,
                "dimensions": {
                    "content": 3.0,
                    "structure": 2.8,
                    "grammar": 2.7,
                    "vocab": 3.0,
                },
                "issues": ["Grammar drift appears in the middle section."],
                "revision_suggestions": ["Rewrite paragraph 2 with shorter, cleaner sentences."],
                "confidence": 0.78,
                "word_count": word_count,
            }
        if task_type == TaskType.WEEKLY_SUMMARY:
            return {
                "summary": "This week shows stable completion and writing remains the main weakness.",
                "completed_tasks": payload.get("completed_tasks", 0),
                "completion_rate": payload.get("completion_rate", 0.0),
                "accuracy_trend": payload.get("accuracy_trend", 0.0),
                "confidence": 0.8,
            }
        return {"confidence": 0.75}


def _use_local_qwen() -> bool:
    return os.getenv("LOCAL_LLM_MODE", "static").lower() == "qwen_local"


def _local_llm_backend() -> str:
    return os.getenv("LOCAL_LLM_BACKEND", "openai_compatible").lower()


def _default_retriever(task_type: TaskType, payload: dict[str, Any]) -> RetrievalResult:
    return RetrievalResult(
        retrieval_version="rag_v1",
        chunks=[
            {
                "source": "question_explanation_guide",
                "content": f"Support context for {task_type.value}",
                "target_id": payload.get("question_id") or payload.get("attempt_id"),
            }
        ],
    )


@lru_cache(maxsize=1)
def get_default_orchestrator() -> AIOrchestrator:
    prompt_registry = PromptRegistry()
    prompt_registry.register_defaults(Path(__file__).resolve().parent / "prompts")

    model_gateway = ModelGateway()
    if _use_local_qwen():
        adapter = (
            TransformersQwenAdapter()
            if _local_llm_backend() == "transformers"
            else LocalQwenAdapter()
        )
        model_gateway.register("gpt-4o-mini", adapter)
        model_gateway.register("gpt-4o", adapter)
    else:
        model_gateway.register("gpt-4o-mini", StaticAdapter())
        model_gateway.register("gpt-4o", StaticAdapter())

    retrieval_service = RetrievalService()
    retrieval_service.set_retriever(_default_retriever)

    deps = AIOrchestratorDeps(
        llm_gateway=model_gateway,
        retrieval_gateway=retrieval_service,
        safety_gateway=SafetyService(),
        prompt_registry=prompt_registry,
        quality_gate=QualityGate(),
    )
    return AIOrchestrator(deps)
