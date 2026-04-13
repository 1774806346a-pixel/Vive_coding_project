from datetime import datetime, timedelta

from app.domain.models import Candle
from app.services.indicator_service import IndicatorService


def test_indicator_service_builds_points() -> None:
    base = datetime(2026, 4, 1, 9, 30, 0)
    candles = [
        Candle(
            symbol="000001",
            interval="1d",
            open=10 + i,
            high=10.5 + i,
            low=9.8 + i,
            close=10.2 + i,
            volume=1000 + i,
            amount=10000 + i,
            timestamp=base + timedelta(days=i),
        )
        for i in range(30)
    ]

    service = IndicatorService()
    result = service.calculate("000001", "1d", candles)

    assert result.symbol == "000001"
    assert result.interval == "1d"
    assert len(result.points) == 30
    assert result.points[-1].ma5 is not None
    assert result.points[-1].rsi14 is not None
