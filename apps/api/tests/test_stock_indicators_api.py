import asyncio
from datetime import datetime, timedelta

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
        self.calls: list[tuple[str, str, DailyRange]] = []

    def search_stocks(self, query: str) -> list[StockIdentity]:
        return []

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    def get_candles(self, symbol: str, interval: str, daily_range: DailyRange = "1y") -> list[Candle]:
        self.calls.append((symbol, interval, daily_range))
        base = datetime(2026, 4, 1, 9, 30, 0)
        count = 30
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
            for i in range(count)
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_indicators_are_cached_on_second_request() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    first = client.get("/api/stocks/000001/indicators", params={"interval": "1d"})
    second = client.get("/api/stocks/000001/indicators", params={"interval": "1d"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert provider.calls == [("000001", "1d", "1y")]
    assert ("stocks:indicators:000001:1d:1y", cache.set_calls[1][1], 600) == cache.set_calls[1]


def test_indicators_use_distinct_cache_keys_for_daily_ranges() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    response_1y = client.get("/api/stocks/000001/indicators", params={"interval": "1d", "range": "1y"})
    response_3y = client.get("/api/stocks/000001/indicators", params={"interval": "1d", "range": "3y"})

    assert response_1y.status_code == 200
    assert response_3y.status_code == 200
    assert provider.calls == [("000001", "1d", "1y"), ("000001", "1d", "3y")]
    assert [call[0] for call in cache.set_calls] == [
        "stocks:candles:000001:1d:1y",
        "stocks:indicators:000001:1d:1y",
        "stocks:candles:000001:1d:3y",
        "stocks:indicators:000001:1d:3y",
    ]


def test_indicators_fall_back_to_provider_when_cached_payload_is_invalid() -> None:
    provider = FakeProvider()
    cache = RecordingCache()
    app.dependency_overrides[get_stock_provider] = lambda: provider
    app.dependency_overrides[get_cache_repository] = lambda: cache
    client = TestClient(app)

    asyncio.run(cache.set("stocks:indicators:000001:1d:1y", {"symbol": "000001"}, ttl_seconds=600))

    response = client.get("/api/stocks/000001/indicators", params={"interval": "1d"})

    assert response.status_code == 200
    assert provider.calls == [("000001", "1d", "1y")]
