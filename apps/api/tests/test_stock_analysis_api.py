from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_analysis_model, get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider
from app.services.web_news_search_service import WebNewsSearchService


class FakeProvider(StockDataProvider):
    def __init__(self) -> None:
        self.candle_calls: list[tuple[str, str, str]] = []

    def search_stocks(self, query: str) -> list[StockIdentity]:
        return [StockIdentity(symbol="000001", name="平安银行", market="A股", exchange="SZ")]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return QuoteSnapshot(
            symbol=symbol,
            price=12.34,
            change=0.23,
            changePercent=1.9,
            turnover=345678901.0,
            turnoverRate=2.4,
            marketCap=12345678900.0,
            timestamp=datetime(2026, 4, 6, 15, 0, 0),
        )

    def get_candles(self, symbol: str, interval: str, daily_range: str = "1y") -> list[Candle]:
        self.candle_calls.append((symbol, interval, daily_range))
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=12.0,
                high=12.5,
                low=11.8,
                close=12.34,
                volume=123456.0,
                amount=654321.0,
                timestamp=datetime(2026, 4, 6, 15, 0, 0),
            )
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return [
            NewsItem(
                symbol=symbol,
                title="平安银行披露季度业绩",
                summary="零售业务恢复，市场关注息差变化。",
                publishedAt=datetime(2026, 4, 6, 10, 0, 0),
                source="东方财富",
                url="https://example.com/news",
            )
        ]


def fake_model(prompt: dict[str, object]) -> dict[str, object]:
    question = str(prompt.get("question") or "").strip()
    if question:
        history = prompt.get("history")
        history_items = history if isinstance(history, list) else []
        relevant_news = prompt.get("relevant_news")
        news_items = relevant_news if isinstance(relevant_news, list) else []
        first_title = str(news_items[0].get("title") or "") if news_items and isinstance(news_items[0], dict) else ""
        return {
            "summary": f"针对问题“{question}”的补充说明。已参考{len(history_items)}轮历史追问。",
            "evidence": ["基于当前股票上下文", f"history_turns={len(history_items)}", first_title or "no_news"],
        }
    return {"summary": "最近走势偏强，量价配合改善。", "evidence": ["最新价: 12.34"]}


def test_analysis_endpoint_returns_summary() -> None:
    provider = FakeProvider()
    original_search = WebNewsSearchService.search
    try:
        WebNewsSearchService.search = lambda self, stock_name, symbol, question="", limit=5: []
        app.dependency_overrides[get_stock_provider] = lambda: provider
        app.dependency_overrides[get_cache_repository] = lambda: InMemoryCacheRepository()
        app.dependency_overrides[get_analysis_model] = lambda: fake_model
        client = TestClient(app)

        response = client.get("/api/stocks/000001/analysis", params={"interval": "1d"})

        assert response.status_code == 200
        body = response.json()
        assert body["stock"]["symbol"] == "000001"
        assert body["summary"] == "最近走势偏强，量价配合改善。"
        assert body["evidence"] == ["最新价: 12.34"]
        assert "不构成投资建议" in body["disclaimer"]
        assert provider.candle_calls == [("000001", "1d", "1y")]
    finally:
        WebNewsSearchService.search = original_search
        app.dependency_overrides.clear()


def test_analysis_follow_up_endpoint_returns_follow_up_summary() -> None:
    provider = FakeProvider()
    original_search = WebNewsSearchService.search
    try:
        WebNewsSearchService.search = lambda self, stock_name, symbol, question="", limit=5: [
            {
                "title": "平安银行 放量 相关新闻",
                "summary": "网页搜索命中放量与成交额变化。",
                "source": "example.com",
                "url": "https://example.com/web-news",
            }
        ]
        app.dependency_overrides[get_stock_provider] = lambda: provider
        app.dependency_overrides[get_cache_repository] = lambda: InMemoryCacheRepository()
        app.dependency_overrides[get_analysis_model] = lambda: fake_model
        client = TestClient(app)

        response = client.post(
            "/api/stocks/000001/analysis/follow-up",
            json={
                "interval": "1d",
                "question": "今天放量意味着什么？",
                "history": [
                    {"question": "最近为什么涨？", "answer": "量价关系改善。"},
                    {"question": "业绩消息重要吗？", "answer": "短期有催化作用。"},
                ],
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert "今天放量意味着什么？" in body["summary"]
        assert "已参考2轮历史追问" in body["summary"]
        assert body["evidence"] == ["基于当前股票上下文", "history_turns=2", "平安银行 放量 相关新闻"]
        assert body["stock"]["symbol"] == "000001"
        assert provider.candle_calls == [("000001", "1d", "1y")]
    finally:
        WebNewsSearchService.search = original_search
        app.dependency_overrides.clear()
