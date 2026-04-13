import asyncio
from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def __init__(self) -> None:
        self.quote_calls = 0

    def search_stocks(self, query: str) -> list[StockIdentity]:
        return []

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        self.quote_calls += 1
        return QuoteSnapshot(
            symbol=symbol,
            price=12.34,
            change=0.56,
            changePercent=4.75,
            turnover=123456.0,
            turnoverRate=2.34,
            marketCap=888888.0,
            timestamp=datetime(2026, 4, 6, 15, 0, 0),
        )

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        return []

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_quote_returns_snapshot() -> None:
    provider = FakeProvider()
    cache = InMemoryCacheRepository()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/000001/quote")

    assert response.status_code == 200
    payload = response.json()
    assert payload["symbol"] == "000001"
    assert payload["price"] == 12.34
    assert payload["changePercent"] == 4.75


def test_quote_uses_cache_on_second_request() -> None:
    provider = FakeProvider()
    cache = InMemoryCacheRepository()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    first = client.get("/api/stocks/000001/quote")
    second = client.get("/api/stocks/000001/quote")

    assert first.status_code == 200
    assert second.status_code == 200
    assert provider.quote_calls == 1


def test_quote_falls_back_to_provider_when_cached_payload_is_invalid() -> None:
    provider = FakeProvider()
    cache = InMemoryCacheRepository()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    asyncio.run(cache.set("stocks:quote:000001", {"symbol": "000001"}, ttl_seconds=60))

    response = client.get("/api/stocks/000001/quote")

    assert response.status_code == 200
    assert provider.quote_calls == 1
    assert response.json()["price"] == 12.34
