from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider
from app.services.news_service import NewsService
from app.services.web_news_search_service import WebNewsSearchService


class RecordingCache(InMemoryCacheRepository):
    def __init__(self) -> None:
        super().__init__()
        self.set_calls: list[tuple[str, object, int]] = []

    async def set(self, key: str, value: object, ttl_seconds: int) -> None:
        self.set_calls.append((key, value, ttl_seconds))
        await super().set(key, value, ttl_seconds)


class FakeProvider(StockDataProvider):
    def __init__(self) -> None:
        self.news_calls = 0

    def search_stocks(self, query: str) -> list[StockIdentity]:
        return []

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        return []

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        self.news_calls += 1
        return [
            NewsItem(
                symbol=symbol,
                title="较早新闻",
                summary="A",
                publishedAt=datetime(2026, 4, 5, 10, 0, 0),
                source="源A",
                url="https://example.com/a",
            ),
            NewsItem(
                symbol=symbol,
                title="最新新闻",
                summary="B",
                publishedAt=datetime(2026, 4, 6, 10, 0, 0),
                source="源B",
                url="https://example.com/b",
            ),
        ]


def test_news_service_returns_sorted_news_with_limit() -> None:
    service = NewsService(provider=FakeProvider(), page_fetcher=lambda url: "")

    result = service.get_recent_news("000001", limit=1)

    assert len(result) == 1
    assert result[0].title == "最新新闻"
    assert result[0].symbol == "000001"


def test_news_service_merges_crawled_excerpt_into_summary() -> None:
    service = NewsService(
        provider=FakeProvider(),
        page_fetcher=lambda url: "网页提到零售业务恢复、息差改善与资金面关注。",
        web_enrich_limit=1,
    )

    result = service.get_recent_news("000001", limit=2)

    assert "网页摘要：网页提到零售业务恢复、息差改善与资金面关注。" in result[0].summary
    assert result[1].summary == "A"


def test_news_route_returns_recent_news() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/000001/news")

    assert response.status_code == 200
    assert response.json()[0]["title"] == "最新新闻"
    assert response.json()[0]["summary"] == "B"


def test_news_route_uses_cache_on_second_request() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    first = client.get("/api/stocks/000001/news")
    second = client.get("/api/stocks/000001/news")

    assert first.status_code == 200
    assert second.status_code == 200
    assert provider.news_calls == 1
    assert cache.set_calls[0][0] == "stocks:news:000001"
    assert cache.set_calls[0][2] == 120


def test_web_news_route_returns_search_results() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    original_search = WebNewsSearchService.search
    try:
        WebNewsSearchService.search = lambda self, stock_name, symbol, question="", limit=5: [
            {
                "title": "平安银行 网页新闻",
                "summary": "网页命中放量相关新闻。",
                "source": "example.com",
                "url": "https://example.com/web-news",
            }
        ]
        app.dependency_overrides[get_stock_provider] = lambda: provider
        app.dependency_overrides[get_cache_repository] = lambda: cache
        client = TestClient(app)

        response = client.get("/api/stocks/000001/web-news", params={"q": "放量意味着什么"})

        assert response.status_code == 200
        assert response.json() == [
            {
                "title": "平安银行 网页新闻",
                "summary": "网页命中放量相关新闻。",
                "source": "example.com",
                "url": "https://example.com/web-news",
            }
        ]
    finally:
        WebNewsSearchService.search = original_search
        app.dependency_overrides.clear()


def test_web_news_route_uses_cache_on_second_request() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    calls: list[tuple[str, str, str, int]] = []
    original_search = WebNewsSearchService.search
    try:
        def fake_search(self, stock_name: str, symbol: str, question: str = "", limit: int = 5):
            calls.append((stock_name, symbol, question, limit))
            return [
                {
                    "title": "平安银行 调试新闻",
                    "summary": "用于验证缓存命中。",
                    "source": "example.com",
                    "url": "https://example.com/debug-news",
                }
            ]

        WebNewsSearchService.search = fake_search
        app.dependency_overrides[get_stock_provider] = lambda: provider
        app.dependency_overrides[get_cache_repository] = lambda: cache
        client = TestClient(app)

        first = client.get("/api/stocks/000001/web-news", params={"q": "放量 意味着 什么"})
        second = client.get("/api/stocks/000001/web-news", params={"q": "放量   意味着   什么"})

        assert first.status_code == 200
        assert second.status_code == 200
        assert len(calls) == 1
        assert calls[0] == ("平安银行", "000001", "放量 意味着 什么", 3)
        assert cache.set_calls[-1][0] == "stocks:web-news:000001:放量 意味着 什么"
        assert cache.set_calls[-1][2] == 120
    finally:
        WebNewsSearchService.search = original_search
        app.dependency_overrides.clear()
