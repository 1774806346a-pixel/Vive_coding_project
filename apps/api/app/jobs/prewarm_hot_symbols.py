from __future__ import annotations

import asyncio

from app.api.deps import get_cache_repository, get_stock_provider
from app.services.indicator_service import IndicatorService

DEFAULT_SEED_SYMBOLS = ["000001", "600519", "300750", "601318", "000858"]
PREWARM_INTERVALS = ["1d", "15m", "30m", "60m"]
HOT_RECENT_KEY = "stocks:hot:recent"


def build_hot_symbols(seed_symbols: list[str], recent_symbols: list[str]) -> list[str]:
    ordered: list[str] = []
    for symbol in [*seed_symbols, *recent_symbols]:
        normalized = symbol.strip()
        if not normalized or normalized in ordered:
            continue
        ordered.append(normalized)
    return ordered


async def prewarm_hot_symbols(limit: int = 20) -> list[str]:
    provider = get_stock_provider()
    cache = get_cache_repository()
    recent_symbols = await cache.get(HOT_RECENT_KEY) or []
    hot_symbols = build_hot_symbols(DEFAULT_SEED_SYMBOLS, list(recent_symbols))[:limit]

    for symbol in hot_symbols:
        quote = provider.get_quote(symbol)
        await cache.set(
            f"stocks:quote:{symbol}",
            quote.model_dump(by_alias=True, mode="json"),
            ttl_seconds=60,
        )

        for interval in PREWARM_INTERVALS:
            daily_range = "1y" if interval == "1d" else "1y"
            candles = provider.get_candles(symbol, interval, daily_range)
            payload = [candle.model_dump(by_alias=True, mode="json") for candle in candles]
            ttl_seconds = 600 if interval == "1d" else 120
            cache_key = f"stocks:candles:{symbol}:{interval}:{daily_range}" if interval == "1d" else f"stocks:candles:{symbol}:{interval}"
            await cache.set(cache_key, payload, ttl_seconds=ttl_seconds)

            indicators = IndicatorService().calculate(symbol, interval, candles)
            indicator_key = f"stocks:indicators:{symbol}:{interval}:{daily_range}" if interval == "1d" else f"stocks:indicators:{symbol}:{interval}"
            await cache.set(indicator_key, indicators.model_dump(by_alias=True, mode="json"), ttl_seconds=ttl_seconds)

    return hot_symbols


def main() -> None:
    asyncio.run(prewarm_hot_symbols())


if __name__ == "__main__":
    main()
