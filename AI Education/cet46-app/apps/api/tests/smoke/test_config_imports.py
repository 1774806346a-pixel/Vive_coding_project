from src.infra.llm.local_qwen_adapter import LocalQwenAdapter
from src.infra.cache.redis_client import redis_client
from src.infra.db.session import SessionLocal
from src.infra.queue import queue_settings


def test_queue_settings_present() -> None:
    assert queue_settings.default_queue
    assert queue_settings.broker_url.startswith("redis://")


def test_db_session_factory_present() -> None:
    assert SessionLocal is not None


def test_redis_client_present() -> None:
    assert redis_client is not None


def test_local_qwen_adapter_reads_env(monkeypatch) -> None:
    monkeypatch.setenv("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1/")
    monkeypatch.setenv("LOCAL_LLM_MODEL_NAME", "qwen4b-route")
    monkeypatch.setenv("LOCAL_LLM_API_KEY", "test-key")
    adapter = LocalQwenAdapter()
    assert adapter.base_url == "http://localhost:11434/v1"
    assert adapter.model_name == "qwen4b-route"
    assert adapter.api_key == "test-key"
