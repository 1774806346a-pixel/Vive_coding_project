from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        return [StockIdentity(symbol="000001", name="平安银行", market="A", exchange="SZSE")]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return QuoteSnapshot(
            symbol=symbol,
            price=12.3,
            change=0.1,
            changePercent=0.8,
            turnover=10000,
            turnoverRate=1.0,
            marketCap=1000000,
            timestamp=datetime(2026, 4, 6, 15, 0, 0),
        )

    def get_candles(self, symbol: str, interval: str, daily_range: str = "1y") -> list[Candle]:
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=12.0,
                high=12.5,
                low=11.9,
                close=12.3,
                volume=1000,
                amount=12000,
                timestamp=datetime(2026, 4, 6, 15, 0, 0),
            )
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return []


def test_core_contracts() -> None:
    app.dependency_overrides[get_stock_provider] = lambda: FakeProvider()
    app.dependency_overrides[get_cache_repository] = lambda: InMemoryCacheRepository()
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/stocks/search", params={"q": "平安"}).status_code == 200
    assert client.get("/api/stocks/000001/quote").status_code == 200
    assert client.get("/api/stocks/000001/detail-core", params={"interval": "1d"}).status_code == 200
    assert client.get("/api/stocks/000001/candles", params={"interval": "1d"}).status_code == 200
    assert (
        client.get("/api/stocks/000001/indicators", params={"interval": "1d"}).status_code
        == 200
    )
    assert client.get("/api/stocks/000001/analysis", params={"interval": "1d"}).status_code == 200
