from app.api import deps


def test_get_analysis_model_returns_fallback_without_api_key(monkeypatch) -> None:
    monkeypatch.setattr(deps.settings, "analysis_provider", "deepseek")
    monkeypatch.setattr(deps.settings, "analysis_api_key", None)

    model = deps.get_analysis_model()
    result = model({"mode": "default", "context": {"quote": {"price": 12.34}}})

    assert "summary" in result
    assert "evidence" in result


def test_get_analysis_model_uses_langchain_chatopenai_when_configured(monkeypatch) -> None:
    class FakeChatOpenAI:
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs

        def invoke(self, messages):
            return type("Response", (), {"content": "DeepSeek 已生成分析结果。"})()

    class FakeModule:
        ChatOpenAI = FakeChatOpenAI

    monkeypatch.setattr(deps.settings, "analysis_provider", "deepseek")
    monkeypatch.setattr(deps.settings, "analysis_api_key", "test-key")
    monkeypatch.setattr(deps.settings, "analysis_model", "deepseek-chat")
    monkeypatch.setattr(deps.settings, "analysis_base_url", "https://api.deepseek.com/v1")
    monkeypatch.setattr(deps.settings, "analysis_temperature", 0.2)

    import sys

    monkeypatch.setitem(sys.modules, "langchain_openai", FakeModule())

    model = deps.get_analysis_model()
    result = model({"mode": "follow_up", "question": "今天为什么放量？", "history": []})

    assert result["summary"] == "DeepSeek 已生成分析结果。"
    assert "deepseek-chat" in result["evidence"][0]
