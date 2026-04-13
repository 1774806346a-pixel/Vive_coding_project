from app.domain.models import Candle, QuoteSnapshot
from app.providers.base import DailyRange, StockDataProvider


class MarketDataService:
    def __init__(self, provider: StockDataProvider) -> None:
        self._provider = provider

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return self._provider.get_quote(symbol)

    def get_candles(self, symbol: str, interval: str, daily_range: DailyRange = "1y") -> list[Candle]:
        return self._provider.get_candles(symbol, interval, daily_range)
