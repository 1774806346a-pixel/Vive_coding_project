from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from ..types import TaskType


class EvaluationStatus(str, Enum):
    PASSED = "passed"
    REVIEW_REQUIRED = "review_required"
    FAILED = "failed"


@dataclass(slots=True)
class QualityDecision:
    status: EvaluationStatus
    confidence: float | None
    reasons: list[str] = field(default_factory=list)
    retryable: bool = False


@dataclass(slots=True)
class QualityGateConfig:
    writing_review_threshold: float = 0.70
    translation_review_threshold: float = 0.70
    explanation_review_threshold: float = 0.70
    score_variance_review_threshold: float = 1.5


class QualityGate:
    def __init__(self, config: QualityGateConfig | None = None) -> None:
        self.config = config or QualityGateConfig()

    def evaluate(self, task_type: TaskType, output: dict[str, Any]) -> QualityDecision:
        if task_type == TaskType.QUESTION_EXPLANATION:
            return self._evaluate_explanation(output)
        if task_type in (TaskType.WRITING_SCORE, TaskType.TRANSLATION_SCORE):
            return self._evaluate_assessment(task_type, output)
        if task_type == TaskType.WEEKLY_SUMMARY:
            return self._evaluate_weekly_summary(output)
        return QualityDecision(status=EvaluationStatus.PASSED, confidence=output.get("confidence"))

    def _evaluate_explanation(self, output: dict[str, Any]) -> QualityDecision:
        required = ["summary", "steps", "mistake_analysis", "next_action"]
        missing = [name for name in required if not output.get(name)]
        confidence = self._safe_float(output.get("confidence"))
        reasons: list[str] = []
        if missing:
            reasons.append(f"missing_fields:{','.join(missing)}")
        if confidence is not None and confidence < self.config.explanation_review_threshold:
            reasons.append("low_confidence")

        if missing:
            return QualityDecision(
                status=EvaluationStatus.FAILED,
                confidence=confidence,
                reasons=reasons,
                retryable=True,
            )
        if reasons:
            return QualityDecision(
                status=EvaluationStatus.REVIEW_REQUIRED,
                confidence=confidence,
                reasons=reasons,
                retryable=False,
            )
        return QualityDecision(status=EvaluationStatus.PASSED, confidence=confidence)

    def _evaluate_assessment(self, task_type: TaskType, output: dict[str, Any]) -> QualityDecision:
        required = ["score_band", "dimensions", "issues", "revision_suggestions"]
        missing = [name for name in required if output.get(name) in (None, "", [])]
        confidence = self._safe_float(output.get("confidence"))
        reasons: list[str] = []
        if missing:
            reasons.append(f"missing_fields:{','.join(missing)}")

        threshold = (
            self.config.writing_review_threshold
            if task_type == TaskType.WRITING_SCORE
            else self.config.translation_review_threshold
        )
        if confidence is not None and confidence < threshold:
            reasons.append("low_confidence")

        score_delta = self._safe_float(output.get("score_delta"))
        if score_delta is not None and score_delta > self.config.score_variance_review_threshold:
            reasons.append("score_variance_too_large")

        if missing:
            return QualityDecision(
                status=EvaluationStatus.FAILED,
                confidence=confidence,
                reasons=reasons,
                retryable=True,
            )
        if reasons:
            return QualityDecision(
                status=EvaluationStatus.REVIEW_REQUIRED,
                confidence=confidence,
                reasons=reasons,
                retryable=False,
            )
        return QualityDecision(status=EvaluationStatus.PASSED, confidence=confidence)

    def _evaluate_weekly_summary(self, output: dict[str, Any]) -> QualityDecision:
        has_base_metrics = all(
            key in output for key in ("completed_tasks", "completion_rate", "accuracy_trend")
        )
        if not has_base_metrics:
            return QualityDecision(
                status=EvaluationStatus.FAILED,
                confidence=None,
                reasons=["missing_base_metrics"],
                retryable=False,
            )
        return QualityDecision(status=EvaluationStatus.PASSED, confidence=output.get("confidence"))

    @staticmethod
    def _safe_float(raw: Any) -> float | None:
        if raw is None:
            return None
        try:
            return float(raw)
        except (TypeError, ValueError):
            return None

