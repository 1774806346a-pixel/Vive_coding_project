from __future__ import annotations

from datetime import datetime, timedelta

from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.providers.base import DailyRange, StockDataProvider


class DemoStockProvider(StockDataProvider):
    def __init__(self) -> None:
        self._stocks = [
            StockIdentity(symbol="000001", name="平安银行", market="A股", exchange="SZ"),
            StockIdentity(symbol="600519", name="贵州茅台", market="A股", exchange="SH"),
            StockIdentity(symbol="300750", name="宁德时代", market="A股", exchange="SZ"),
        ]

    def search_stocks(self, query: str) -> list[StockIdentity]:
        keyword = query.strip().lower()
        if not keyword:
            return self._stocks
        return [
            stock
            for stock in self._stocks
            if keyword in stock.symbol.lower() or keyword in stock.name.lower()
        ]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        base_price = {"000001": 12.34, "600519": 1488.0, "300750": 201.5}.get(symbol, 10.0)
        return QuoteSnapshot(
            symbol=symbol,
            price=base_price,
            change=0.23,
            changePercent=1.9,
            turnover=345678901.0,
            turnoverRate=2.4,
            marketCap=12345678900.0,
            timestamp=datetime.now(),
        )

    def get_candles(self, symbol: str, interval: str, daily_range: DailyRange = "1y") -> list[Candle]:
        now = datetime.now().replace(second=0, microsecond=0)
        if interval == "1d":
            step = timedelta(days=1)
            count = 252 if daily_range == "1y" else 756 if daily_range == "3y" else 1200
        elif interval == "15m":
            step = timedelta(minutes=15)
            count = 32
        elif interval == "30m":
            step = timedelta(minutes=30)
            count = 32
        else:
            step = timedelta(hours=1)
            count = 32

        quote = self.get_quote(symbol)
        candles: list[Candle] = []
        for idx in range(count):
            ts = now - step * (count - idx)
            drift = (idx % 6 - 2) * 0.12
            close = round(quote.price + drift, 2)
            open_price = round(close - 0.08, 2)
            high = round(close + 0.16, 2)
            low = round(close - 0.18, 2)
            candles.append(
                Candle(
                    symbol=symbol,
                    interval=interval,
                    open=open_price,
                    high=high,
                    low=low,
                    close=close,
                    volume=120000 + idx * 1500,
                    amount=900000 + idx * 18000,
                    timestamp=ts,
                )
            )
        return candles

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        now = datetime.now().replace(second=0, microsecond=0)
        return [
            NewsItem(
                symbol=symbol,
                title=f"{symbol} 最近披露经营进展",
                summary="这是开发环境下的示例新闻，用于本地联调演示。",
                publishedAt=now - timedelta(hours=3),
                source="Demo Feed",
                url="https://example.com/demo-news-1",
            ),
            NewsItem(
                symbol=symbol,
                title=f"{symbol} 市场关注度上升",
                summary="示例数据：用于驱动新闻摘要与 AI 说明联调。",
                publishedAt=now - timedelta(hours=8),
                source="Demo Feed",
                url="https://example.com/demo-news-2",
            ),
        ]
