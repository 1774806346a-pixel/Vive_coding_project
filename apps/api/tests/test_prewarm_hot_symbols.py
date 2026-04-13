import asyncio
from datetime import datetime

from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.jobs import prewarm_hot_symbols as prewarm_module
from app.jobs.prewarm_hot_symbols import build_hot_symbols, prewarm_hot_symbols
from app.providers.base import StockDataProvider


class RecordingCache:
    def __init__(self) -> None:
        self.values = {"stocks:hot:recent": ["300750"]}
        self.set_calls: list[tuple[str, object, int]] = []

    async def get(self, key: str) -> object | None:
        return self.values.get(key)

    async def set(self, key: str, value: object, ttl_seconds: int) -> None:
        self.values[key] = value
        self.set_calls.append((key, value, ttl_seconds))


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        return []

    def get_quote(self, symbol: str) -> QuoteSnapshot:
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

    def get_candles(self, symbol: str, interval: str, daily_range: str = "1y") -> list[Candle]:
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=10.0,
                high=10.5,
                low=9.8,
                close=10.2,
                volume=1000,
                amount=10000,
                timestamp=datetime(2026, 4, 6, 15, 0, 0),
            )
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_build_hot_symbols_merges_seed_and_recent_symbols() -> None:
    result = build_hot_symbols(seed_symbols=["000001", "600519"], recent_symbols=["000001", "300750"])

    assert result == ["000001", "600519", "300750"]


def test_build_hot_symbols_skips_empty_values() -> None:
    result = build_hot_symbols(seed_symbols=["000001", ""], recent_symbols=["  ", "300750"])

    assert result == ["000001", "300750"]


def test_prewarm_writes_quote_and_candle_cache_entries(monkeypatch) -> None:
    cache = RecordingCache()
    provider = FakeProvider()
    monkeypatch.setattr(prewarm_module, "get_cache_repository", lambda: cache)
    monkeypatch.setattr(prewarm_module, "get_stock_provider", lambda: provider)

    hot_symbols = asyncio.run(prewarm_hot_symbols(limit=2))

    assert hot_symbols == ["000001", "600519"]
    assert ("stocks:quote:000001", cache.values["stocks:quote:000001"], 60) in cache.set_calls
    assert ("stocks:candles:000001:1d:1y", cache.values["stocks:candles:000001:1d:1y"], 600) in cache.set_calls
    assert ("stocks:indicators:000001:1d:1y", cache.values["stocks:indicators:000001:1d:1y"], 600) in cache.set_calls
    assert ("stocks:candles:000001:15m", cache.values["stocks:candles:000001:15m"], 120) in cache.set_calls
    assert ("stocks:indicators:000001:15m", cache.values["stocks:indicators:000001:15m"], 120) in cache.set_calls


def test_prewarm_writes_json_safe_payloads(monkeypatch) -> None:
    cache = RecordingCache()
    provider = FakeProvider()
    monkeypatch.setattr(prewarm_module, "get_cache_repository", lambda: cache)
    monkeypatch.setattr(prewarm_module, "get_stock_provider", lambda: provider)

    asyncio.run(prewarm_hot_symbols(limit=1))

    quote_payload = cache.values["stocks:quote:000001"]
    candles_payload = cache.values["stocks:candles:000001:1d:1y"]
    indicators_payload = cache.values["stocks:indicators:000001:1d:1y"]

    assert quote_payload["timestamp"] == "2026-04-06T15:00:00"
    assert candles_payload[0]["timestamp"] == "2026-04-06T15:00:00"
    assert indicators_payload["symbol"] == "000001"
