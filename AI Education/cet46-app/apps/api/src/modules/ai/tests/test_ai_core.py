from __future__ import annotations

import sys
import unittest
from pathlib import Path


SRC_ROOT = Path(__file__).resolve().parents[3]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from infra.moderation.safety_service import SafetyService  # noqa: E402
from modules.ai.evaluators.quality_gate import EvaluationStatus, QualityGate  # noqa: E402
from modules.ai.orchestrator import AIOrchestrator, AIOrchestratorDeps  # noqa: E402
from modules.ai.prompt_registry import PromptRegistry, PromptTemplate  # noqa: E402
from modules.ai.routing.route_table import get_routing_decision  # noqa: E402
from modules.ai.types import TaskType  # noqa: E402


class PromptRegistryTests(unittest.TestCase):
    def test_reject_invalid_prompt_version(self) -> None:
        registry = PromptRegistry()
        with self.assertRaises(ValueError):
            registry.register(
                PromptTemplate(
                    task_type=TaskType.WRITING_SCORE,
                    prompt_version="invalid_version",
                    system_rules=["rule"],
                    required_output=["score_band"],
                    body={"prompt_version": "invalid_version"},
                )
            )


class RoutingAndQualityTests(unittest.TestCase):
    def test_route_table_for_writing_score_is_async(self) -> None:
        decision = get_routing_decision(TaskType.WRITING_SCORE)
        self.assertTrue(decision.is_async)
        self.assertEqual(decision.route_name, "writing_score_high_quality")

    def test_quality_gate_marks_review_required_for_low_confidence(self) -> None:
        gate = QualityGate()
        decision = gate.evaluate(
            TaskType.WRITING_SCORE,
            {
                "score_band": 11.5,
                "dimensions": {"content": 3.0},
                "issues": ["grammar"],
                "revision_suggestions": ["revise tense"],
                "confidence": 0.55,
            },
        )
        self.assertEqual(decision.status, EvaluationStatus.REVIEW_REQUIRED)
        self.assertIn("low_confidence", decision.reasons)


class _FakeLLM:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def generate(self, *, model, task_type, prompt_version, payload, context):
        self.calls.append(model)
        if model == "gpt-4o-mini":
            raise RuntimeError("primary failure")
        return {
            "summary": "ok",
            "steps": ["s1"],
            "mistake_analysis": "m",
            "next_action": "n",
            "confidence": 0.8,
        }


class _FakeRetrieval:
    async def retrieve(self, *, task_type, payload):
        return {"retrieval_version": "rag_v1", "chunks": [{"id": "c1"}]}


class _FakeSafety:
    def review_input(self, *, task_type, payload):
        return "allow", []

    def review_output(self, *, task_type, output):
        return "allow", []


class OrchestratorFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_orchestrator_uses_fallback_when_primary_fails(self) -> None:
        registry = PromptRegistry()
        registry.register(
            PromptTemplate(
                task_type=TaskType.QUESTION_EXPLANATION,
                prompt_version="explanation_v1.0",
                system_rules=["rule"],
                required_output=["summary", "steps", "mistake_analysis", "next_action"],
                body={"prompt_version": "explanation_v1.0"},
            )
        )
        llm = _FakeLLM()
        orchestrator = AIOrchestrator(
            AIOrchestratorDeps(
                llm_gateway=llm,
                retrieval_gateway=_FakeRetrieval(),
                safety_gateway=_FakeSafety(),
                prompt_registry=registry,
                quality_gate=QualityGate(),
            )
        )
        result = await orchestrator.run(
            task_type=TaskType.QUESTION_EXPLANATION,
            payload={"question": "why"},
            trace_id="trace-1",
        )
        self.assertEqual(result.status.value, "completed")
        self.assertTrue(result.trace.fallback_used)
        self.assertEqual(llm.calls, ["gpt-4o-mini", "gpt-4o"])


class SafetyServiceTests(unittest.TestCase):
    def test_safety_blocks_cheating_input(self) -> None:
        safety = SafetyService()
        action, reasons = safety.review_input(
            task_type=TaskType.WRITING_SCORE,
            payload={"submission_text": "请帮我代写完整作文"},
        )
        self.assertEqual(action, "block")
        self.assertIn("academic_integrity_violation", reasons)


if __name__ == "__main__":
    unittest.main()
