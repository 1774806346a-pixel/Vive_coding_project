from app.domain.models import Candle, IndicatorPoint, IndicatorResponse


class IndicatorService:
    def calculate(self, symbol: str, interval: str, candles: list[Candle]) -> IndicatorResponse:
        closes = [c.close for c in candles]
        ema12 = self._ema(closes, 12)
        ema26 = self._ema(closes, 26)
        dif = [a - b for a, b in zip(ema12, ema26)]
        dea = self._ema(dif, 9)

        points: list[IndicatorPoint] = []
        for idx, candle in enumerate(candles):
            macd = dif[idx] if idx < len(dif) else None
            signal = dea[idx] if idx < len(dea) else None
            histogram = (macd - signal) * 2 if macd is not None and signal is not None else None
            points.append(
                IndicatorPoint(
                    timestamp=candle.timestamp,
                    ma5=self._sma(closes, idx, 5),
                    ma10=self._sma(closes, idx, 10),
                    ma20=self._sma(closes, idx, 20),
                    macd=macd,
                    signal=signal,
                    histogram=histogram,
                    rsi14=self._rsi(closes, idx, 14),
                )
            )

        return IndicatorResponse(symbol=symbol, interval=interval, points=points)

    def _sma(self, values: list[float], idx: int, window: int) -> float | None:
        if idx + 1 < window:
            return None
        frame = values[idx - window + 1 : idx + 1]
        return sum(frame) / window

    def _ema(self, values: list[float], window: int) -> list[float]:
        if not values:
            return []
        k = 2 / (window + 1)
        ema = [values[0]]
        for value in values[1:]:
            ema.append((value - ema[-1]) * k + ema[-1])
        return ema

    def _rsi(self, values: list[float], idx: int, window: int) -> float | None:
        if idx < window:
            return None
        changes = [values[i] - values[i - 1] for i in range(idx - window + 1, idx + 1)]
        gains = sum(change for change in changes if change > 0)
        losses = abs(sum(change for change in changes if change < 0))
        if losses == 0:
            return 100.0
        rs = gains / losses
        return 100 - (100 / (1 + rs))
