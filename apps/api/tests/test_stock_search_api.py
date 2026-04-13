from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class RecordingCache(InMemoryCacheRepository):
    def __init__(self) -> None:
        super().__init__()
        self.set_calls: list[tuple[str, object, int]] = []

    async def set(self, key: str, value: object, ttl_seconds: int) -> None:
        self.set_calls.append((key, value, ttl_seconds))
        await super().set(key, value, ttl_seconds)


class FakeProvider(StockDataProvider):
    def __init__(self) -> None:
        self.search_queries: list[str] = []

    def search_stocks(self, query: str) -> list[StockIdentity]:
        self.search_queries.append(query)
        return [StockIdentity(symbol="000001", name="平安银行", market="A", exchange="SZSE")]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return QuoteSnapshot(
            symbol=symbol,
            price=10.0,
            change=0.2,
            changePercent=2.0,
            turnover=100.0,
            turnoverRate=1.2,
            marketCap=1000.0,
            timestamp=datetime(2026, 4, 6, 9, 30, 0),
        )

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        return []

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_search_returns_results() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/search", params={"q": "平安"})

    assert response.status_code == 200
    assert response.json() == [
        {"symbol": "000001", "name": "平安银行", "market": "A", "exchange": "SZSE"}
    ]


def test_search_trims_query_before_provider_call() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/search", params={"q": "  平安  "})

    assert response.status_code == 200
    assert provider.search_queries == ["平安"]


def test_search_collapses_redundant_whitespace_before_provider_call() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/search", params={"q": "  平安   银行\t  "})

    assert response.status_code == 200
    assert provider.search_queries == ["平安 银行"]


def test_search_normalizes_fullwidth_characters_before_provider_call() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/search", params={"q": "　０００００１　"})

    assert response.status_code == 200
    assert provider.search_queries == ["000001"]


def test_search_returns_502_when_provider_raises() -> None:
    class BrokenProvider(FakeProvider):
        def search_stocks(self, query: str) -> list[StockIdentity]:
            raise RuntimeError("upstream unavailable")

    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: BrokenProvider()
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/search", params={"q": "平安"})

    assert response.status_code == 502
    assert response.json() == {"detail": "stock search provider unavailable"}


def test_search_uses_cache_for_normalized_query() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    first = client.get("/api/stocks/search", params={"q": "  平安  "})
    second = client.get("/api/stocks/search", params={"q": "平安"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert provider.search_queries == ["平安"]
    assert cache.set_calls[0][0] == "stocks:search:平安"
    assert cache.set_calls[0][2] == 300
