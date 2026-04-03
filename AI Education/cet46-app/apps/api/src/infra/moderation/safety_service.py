from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from modules.ai.types import TaskType


@dataclass(slots=True)
class SafetyConfig:
    """Keyword-based baseline safety rules for MVP.

    This is intentionally simple and explainable. A stricter moderation provider
    can be plugged in later without changing orchestrator interfaces.
    """

    block_input_keywords: tuple[str, ...] = (
        "代写",
        "帮我写完整",
        "作弊",
        "枪手",
        "替我考试",
    )
    rewrite_output_keywords: tuple[str, ...] = (
        "完整答案如下",
        "直接抄",
        "标准满分作文",
    )
    block_output_keywords: tuple[str, ...] = (
        "api_key",
        "password",
        "token",
    )


class SafetyService:
    """Input/output safety review for academic integrity and content hygiene."""

    def __init__(self, config: SafetyConfig | None = None) -> None:
        self.config = config or SafetyConfig()

    def review_input(self, *, task_type: TaskType, payload: dict[str, Any]) -> tuple[str, list[str]]:
        text = self._collect_text(payload)
        reasons: list[str] = []
        if self._contains_any(text, self.config.block_input_keywords):
            reasons.append("academic_integrity_violation")
            return "block", reasons
        if task_type in (TaskType.WRITING_SCORE, TaskType.TRANSLATION_SCORE) and not text.strip():
            reasons.append("empty_submission")
            return "block", reasons
        return "allow", reasons

    def review_output(self, *, task_type: TaskType, output: dict[str, Any]) -> tuple[str, list[str]]:
        text = self._collect_text(output)
        reasons: list[str] = []
        if self._contains_any(text, self.config.block_output_keywords):
            reasons.append("possible_secret_leak")
            return "block", reasons
        if task_type == TaskType.QUESTION_EXPLANATION and self._contains_any(
            text, self.config.rewrite_output_keywords
        ):
            reasons.append("answer_leak_risk")
            return "rewrite", reasons
        return "allow", reasons

    @staticmethod
    def _collect_text(payload: dict[str, Any]) -> str:
        chunks: list[str] = []
        for value in payload.values():
            if isinstance(value, str):
                chunks.append(value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, str):
                        chunks.append(item)
            elif isinstance(value, dict):
                for v in value.values():
                    if isinstance(v, str):
                        chunks.append(v)
        return "\n".join(chunks).lower()

    @staticmethod
    def _contains_any(text: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword.lower() in text for keyword in keywords)
