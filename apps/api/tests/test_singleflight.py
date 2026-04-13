import asyncio
from datetime import datetime, timedelta

from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.providers.base import DailyRange, StockDataProvider
from app.api import routes as routes_pkg
from app.api.routes.stocks import _load_candles_cached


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
            for i in range(3)
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_singleflight_deduplicates_concurrent_candle_misses() -> None:
    cache = InMemoryCacheRepository()
    provider = FakeProvider()

    async def run_test() -> None:
        await asyncio.gather(
            _load_candles_cached(cache, provider, "000001", "1d", "1y"),
            _load_candles_cached(cache, provider, "000001", "1d", "1y"),
            _load_candles_cached(cache, provider, "000001", "1d", "1y"),
        )

    asyncio.run(run_test())

    assert provider.calls == [("000001", "1d", "1y")]
