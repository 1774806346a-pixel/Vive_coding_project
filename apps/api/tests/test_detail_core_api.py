from datetime import datetime, timedelta

import asyncio

from fastapi.testclient import TestClient

from app.api.deps import get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import DailyRange, StockDataProvider


class RecordingCache(InMemoryCacheRepository):
    def __init__(self) -> None:
        super().__init__()
        self.set_calls: list[tuple[str, object, int]] = []

    async def set(self, key: str, value: object, ttl_seconds: int) -> None:
        self.set_calls.append((key, value, ttl_seconds))
        await super().set(key, value, ttl_seconds)


class FakeProvider(StockDataProvider):
    def __init__(self) -> None:
        self.quote_calls = 0
        self.candle_calls: list[tuple[str, str, DailyRange]] = []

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

    def get_candles(self, symbol: str, interval: str, daily_range: DailyRange = "1y") -> list[Candle]:
        self.candle_calls.append((symbol, interval, daily_range))
        base = datetime(2026, 4, 1, 9, 30, 0)
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=10.0 + i,
                high=10.5 + i,
                low=9.8 + i,
                close=10.2 + i,
                volume=1000 + i,
                amount=10000 + i,
                timestamp=base + timedelta(days=i),
            )
            for i in range(30)
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_detail_core_returns_quote_candles_and_indicators() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/000001/detail-core", params={"interval": "1d"})

    assert response.status_code == 200
    body = response.json()
    assert body["quote"]["symbol"] == "000001"
    assert len(body["candles"]) == 30
    assert body["indicators"]["symbol"] == "000001"


def test_detail_core_reuses_existing_caches_on_second_request() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    first = client.get("/api/stocks/000001/detail-core", params={"interval": "1d"})
    second = client.get("/api/stocks/000001/detail-core", params={"interval": "1d"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert provider.quote_calls == 1
    assert provider.candle_calls == [("000001", "1d", "1y")]


def test_detail_core_writes_hot_recent_key() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/600519/detail-core", params={"interval": "1d"})

    assert response.status_code == 200
    hot_recent = asyncio.run(cache.get("stocks:hot:recent"))
    assert isinstance(hot_recent, list)
    assert hot_recent[0] == "600519"


def test_detail_core_writes_bundled_cache_entry() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response = client.get("/api/stocks/000001/detail-core", params={"interval": "1d"})

    assert response.status_code == 200
    assert any(call[0] == "stocks:detail-core:000001:1d:1y" for call in cache.set_calls)


def test_detail_core_uses_bundled_cache_on_second_request() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    first = client.get("/api/stocks/000001/detail-core", params={"interval": "1d"})
    quote_calls_after_first = provider.quote_calls
    candle_calls_after_first = list(provider.candle_calls)
    second = client.get("/api/stocks/000001/detail-core", params={"interval": "1d"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert provider.quote_calls == quote_calls_after_first
    assert provider.candle_calls == candle_calls_after_first
