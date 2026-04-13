from abc import ABC, abstractmethod
from typing import Literal

from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity

DailyRange = Literal["1y", "3y", "all"]


class StockDataProvider(ABC):
    @abstractmethod
    def search_stocks(self, query: str) -> list[StockIdentity]:
        raise NotImplementedError

    @abstractmethod
    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    @abstractmethod
    def get_candles(self, symbol: str, interval: str, daily_range: DailyRange = "1y") -> list[Candle]:
        raise NotImplementedError

    @abstractmethod
    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        raise NotImplementedError
