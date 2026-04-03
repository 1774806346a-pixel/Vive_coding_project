from __future__ import annotations

from modules.ai.types import TaskType
from infra.llm.transformers_qwen_adapter import TransformersQwenAdapter
from modules.ai.runtime import LocalQwenAdapter, StaticAdapter, get_default_orchestrator


def _reset_orchestrator_cache() -> None:
    get_default_orchestrator.cache_clear()


def test_runtime_uses_local_qwen_when_enabled(monkeypatch) -> None:
    monkeypatch.delenv("LOCAL_LLM_MODE", raising=False)
    monkeypatch.setenv("LOCAL_LLM_MODE", "qwen_local")
    monkeypatch.setenv("LOCAL_LLM_BACKEND", "openai_compatible")
    _reset_orchestrator_cache()
    orchestrator = get_default_orchestrator()
    llm_gateway = orchestrator.deps.llm_gateway
    assert llm_gateway.is_registered("gpt-4o-mini")
    assert llm_gateway.is_registered("gpt-4o")
    adapter = llm_gateway._registry["gpt-4o"].adapter
    assert isinstance(adapter, LocalQwenAdapter)
    _reset_orchestrator_cache()


def test_runtime_defaults_to_static_adapter(monkeypatch) -> None:
    monkeypatch.delenv("LOCAL_LLM_MODE", raising=False)
    monkeypatch.delenv("LOCAL_LLM_BACKEND", raising=False)
    _reset_orchestrator_cache()
    orchestrator = get_default_orchestrator()
    llm_gateway = orchestrator.deps.llm_gateway
    adapter = llm_gateway._registry["gpt-4o"].adapter
    assert isinstance(adapter, StaticAdapter)
    _reset_orchestrator_cache()


def test_runtime_uses_transformers_qwen_when_requested(monkeypatch) -> None:
    monkeypatch.setenv("LOCAL_LLM_MODE", "qwen_local")
    monkeypatch.setenv("LOCAL_LLM_BACKEND", "transformers")
    _reset_orchestrator_cache()
    orchestrator = get_default_orchestrator()
    adapter = orchestrator.deps.llm_gateway._registry["gpt-4o"].adapter
    assert isinstance(adapter, TransformersQwenAdapter)
    _reset_orchestrator_cache()


def test_local_qwen_coerces_valid_json_explanation() -> None:
    output = LocalQwenAdapter._coerce_output(
        task_type=TaskType.QUESTION_EXPLANATION,
        content='{"summary":"s","steps":["a","b"],"mistake_analysis":"m","next_action":"n","confidence":0.8}',
        payload={},
        context=None,
    )
    assert output["summary"] == "s"
    assert output["steps"] == ["a", "b"]


def test_local_qwen_falls_back_to_structured_explanation_when_content_is_not_json() -> None:
    output = LocalQwenAdapter._coerce_output(
        task_type=TaskType.QUESTION_EXPLANATION,
        content="This is not valid JSON",
        payload={
            "question_subtype": "reading_short_answer",
            "user_answer": "retrieval improves memory",
            "reference_answer": "active recall strengthens comprehension",
            "key_points": ["active recall", "comprehension"],
        },
        context=None,
    )
    assert output["summary"]
    assert output["mistake_analysis"]
    assert output["next_action"]
