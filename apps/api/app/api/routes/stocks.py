import asyncio
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError

from app.api.deps import get_analysis_model, get_cache_repository, get_stock_provider
from app.core.cache import CacheRepository
from app.domain.models import (
    AnalysisResponse,
    Candle,
    DailyRange,
    DetailCoreResponse,
    FollowUpRequest,
    FollowUpTurn,
    IndicatorResponse,
    NewsItem,
    QuoteSnapshot,
    StockIdentity,
    WebNewsSearchResult,
)
from app.providers.base import StockDataProvider
from app.services.analysis_service import AnalysisService
from app.services.indicator_service import IndicatorService
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.search_service import SearchService
from app.services.web_news_search_service import WebNewsSearchService

router = APIRouter(prefix="/stocks", tags=["stocks"])
Interval = Literal["1d", "15m", "30m", "60m"]
SEARCH_CACHE_TTL_SECONDS = 300
QUOTE_CACHE_TTL_SECONDS = 60
NEWS_CACHE_TTL_SECONDS = 120
WEB_NEWS_CACHE_TTL_SECONDS = 120
ANALYSIS_CACHE_TTL_SECONDS = 120
INTRADAY_CANDLES_CACHE_TTL_SECONDS = 120
DAILY_CANDLES_CACHE_TTL_SECONDS = 600
HOT_RECENT_KEY = "stocks:hot:recent"
HOT_RECENT_TTL_SECONDS = 60 * 60 * 24 * 7
HOT_RECENT_MAX_ITEMS = 100
_INFLIGHT_LOCK = asyncio.Lock()
_INFLIGHT_TASKS: dict[str, asyncio.Task[Any]] = {}


def _json_dump_model(model: Any) -> dict[str, Any]:
    return model.model_dump(by_alias=True, mode="json")


def _json_dump_models(models: list[Any]) -> list[dict[str, Any]]:
    return [_json_dump_model(model) for model in models]


def _normalize_daily_range(interval: Interval, daily_range: DailyRange | None) -> DailyRange | None:
    if interval != "1d":
        return None
    return daily_range or "1y"


def _candles_cache_ttl(interval: Interval) -> int:
    return DAILY_CANDLES_CACHE_TTL_SECONDS if interval == "1d" else INTRADAY_CANDLES_CACHE_TTL_SECONDS


def _candles_cache_key(symbol: str, interval: Interval, daily_range: DailyRange | None) -> str:
    normalized_range = _normalize_daily_range(interval, daily_range)
    if interval == "1d":
        return f"stocks:candles:{symbol}:{interval}:{normalized_range}"
    return f"stocks:candles:{symbol}:{interval}"


def _analysis_cache_key(symbol: str, interval: Interval, daily_range: DailyRange | None) -> str:
    normalized_range = _normalize_daily_range(interval, daily_range)
    if interval == "1d":
        return f"stocks:analysis:{symbol}:{interval}:{normalized_range}"
    return f"stocks:analysis:{symbol}:{interval}"


def _indicators_cache_key(symbol: str, interval: Interval, daily_range: DailyRange | None) -> str:
    normalized_range = _normalize_daily_range(interval, daily_range)
    if interval == "1d":
        return f"stocks:indicators:{symbol}:{interval}:{normalized_range}"
    return f"stocks:indicators:{symbol}:{interval}"


def _detail_core_cache_key(symbol: str, interval: Interval, daily_range: DailyRange | None) -> str:
    normalized_range = _normalize_daily_range(interval, daily_range)
    if interval == "1d":
        return f"stocks:detail-core:{symbol}:{interval}:{normalized_range}"
    return f"stocks:detail-core:{symbol}:{interval}"


def _parse_model(payload: Any, model_type: type[Any]) -> Any | None:
    try:
        return model_type.model_validate(payload)
    except ValidationError:
        return None


def _parse_models(payload: Any, model_type: type[Any]) -> list[Any] | None:
    if not isinstance(payload, list):
        return None

    parsed: list[Any] = []
    try:
        for item in payload:
            parsed.append(model_type.model_validate(item))
    except ValidationError:
        return None
    return parsed


async def _singleflight(cache_key: str, coro_factory) -> Any:
    async with _INFLIGHT_LOCK:
        task = _INFLIGHT_TASKS.get(cache_key)
        if task is None:
            task = asyncio.create_task(coro_factory())
            _INFLIGHT_TASKS[cache_key] = task

    try:
        return await task
    finally:
        async with _INFLIGHT_LOCK:
            if _INFLIGHT_TASKS.get(cache_key) is task:
                _INFLIGHT_TASKS.pop(cache_key, None)


async def _record_hot_symbol(cache: CacheRepository, symbol: str) -> None:
    normalized = symbol.strip()
    if not normalized:
        return

    current = await cache.get(HOT_RECENT_KEY)
    items = [item.strip() for item in current if isinstance(item, str)] if isinstance(current, list) else []
    merged = [normalized, *items]
    deduped: list[str] = []
    for item in merged:
        if item and item not in deduped:
            deduped.append(item)
    await cache.set(HOT_RECENT_KEY, deduped[:HOT_RECENT_MAX_ITEMS], ttl_seconds=HOT_RECENT_TTL_SECONDS)


@router.get("/search", response_model=list[StockIdentity])
async def search_stocks(
    q: str = Query(..., min_length=1),
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> list[StockIdentity]:
    normalized_query = SearchService.normalize_query(q)
    cache_key = f"stocks:search:{normalized_query}"
    cached = await cache.get(cache_key)
    cached_items = _parse_models(cached, StockIdentity)
    if cached_items is not None:
        return cached_items

    try:
        result = await run_in_threadpool(SearchService(provider).search, q)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="stock search provider unavailable") from exc

    await cache.set(cache_key, _json_dump_models(result), ttl_seconds=SEARCH_CACHE_TTL_SECONDS)
    return result


@router.get("/{symbol}/quote", response_model=QuoteSnapshot)
async def get_quote(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> QuoteSnapshot:
    return await _load_quote_cached(cache, provider, symbol)


@router.get("/{symbol}/detail-core", response_model=DetailCoreResponse)
async def get_detail_core(
    symbol: str,
    interval: Interval,
    range: DailyRange | None = Query(default=None),
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> DetailCoreResponse:
    daily_range = _normalize_daily_range(interval, range)
    cache_key = _detail_core_cache_key(symbol, interval, daily_range)
    cached = await cache.get(cache_key)
    cached_detail = _parse_model(cached, DetailCoreResponse)
    if cached_detail is not None:
        try:
            await _record_hot_symbol(cache, symbol)
        except Exception:
            pass
        return cached_detail

    async def load() -> DetailCoreResponse:
        second_cached = await cache.get(cache_key)
        second_detail = _parse_model(second_cached, DetailCoreResponse)
        if second_detail is not None:
            return second_detail

        quote = await _load_quote_cached(cache, provider, symbol)
        candles = await _load_candles_cached(cache, provider, symbol, interval, daily_range)
        indicators = await _load_indicators_cached(cache, provider, symbol, interval, daily_range)
        detail = DetailCoreResponse(quote=quote, candles=candles, indicators=indicators)
        await cache.set(cache_key, _json_dump_model(detail), ttl_seconds=_candles_cache_ttl(interval))
        return detail

    detail = await _singleflight(cache_key, load)
    try:
        await _record_hot_symbol(cache, symbol)
    except Exception:
        pass
    return detail


@router.get("/{symbol}/candles", response_model=list[Candle])
async def get_candles(
    symbol: str,
    interval: Interval,
    range: DailyRange | None = Query(default=None),
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> list[Candle]:
    daily_range = _normalize_daily_range(interval, range)
    return await _load_candles_cached(cache, provider, symbol, interval, daily_range)


@router.get("/{symbol}/indicators", response_model=IndicatorResponse)
async def get_indicators(
    symbol: str,
    interval: Interval,
    range: DailyRange | None = Query(default=None),
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> IndicatorResponse:
    daily_range = _normalize_daily_range(interval, range)
    return await _load_indicators_cached(cache, provider, symbol, interval, daily_range)


@router.get("/{symbol}/news", response_model=list[NewsItem])
async def get_news(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> list[NewsItem]:
    return await _load_news_cached(cache, provider, symbol)


@router.get("/{symbol}/web-news", response_model=list[WebNewsSearchResult])
async def get_web_news(
    symbol: str,
    q: str = Query(default=""),
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
) -> list[WebNewsSearchResult]:
    stock = _resolve_stock_identity(provider, symbol)
    return await _load_web_news_cached(cache, stock, q)


def _resolve_stock_identity(provider: StockDataProvider, symbol: str) -> StockIdentity:
    search_result = SearchService(provider).search(symbol)
    if search_result:
        return search_result[0]
    return StockIdentity(symbol=symbol, name=symbol, market="A股", exchange="SZ")


async def _load_quote_cached(
    cache: CacheRepository,
    provider: StockDataProvider,
    symbol: str,
) -> QuoteSnapshot:
    cache_key = f"stocks:quote:{symbol}"
    cached = await cache.get(cache_key)
    cached_quote = _parse_model(cached, QuoteSnapshot)
    if cached_quote is not None:
        return cached_quote

    async def load() -> QuoteSnapshot:
        second_cached = await cache.get(cache_key)
        second_quote = _parse_model(second_cached, QuoteSnapshot)
        if second_quote is not None:
            return second_quote
        quote = await run_in_threadpool(MarketDataService(provider).get_quote, symbol)
        await cache.set(cache_key, _json_dump_model(quote), ttl_seconds=QUOTE_CACHE_TTL_SECONDS)
        return quote

    return await _singleflight(cache_key, load)


async def _load_candles_cached(
    cache: CacheRepository,
    provider: StockDataProvider,
    symbol: str,
    interval: Interval,
    daily_range: DailyRange | None,
) -> list[Candle]:
    cache_key = _candles_cache_key(symbol, interval, daily_range)
    cached = await cache.get(cache_key)
    cached_candles = _parse_models(cached, Candle)
    if cached_candles is not None:
        return cached_candles

    async def load() -> list[Candle]:
        second_cached = await cache.get(cache_key)
        second_candles = _parse_models(second_cached, Candle)
        if second_candles is not None:
            return second_candles
        candles = await run_in_threadpool(MarketDataService(provider).get_candles, symbol, interval, daily_range or "1y")
        await cache.set(cache_key, _json_dump_models(candles), ttl_seconds=_candles_cache_ttl(interval))
        return candles

    return await _singleflight(cache_key, load)


async def _load_indicators_cached(
    cache: CacheRepository,
    provider: StockDataProvider,
    symbol: str,
    interval: Interval,
    daily_range: DailyRange | None,
) -> IndicatorResponse:
    cache_key = _indicators_cache_key(symbol, interval, daily_range)
    cached = await cache.get(cache_key)
    cached_indicators = _parse_model(cached, IndicatorResponse)
    if cached_indicators is not None:
        return cached_indicators

    async def load() -> IndicatorResponse:
        second_cached = await cache.get(cache_key)
        second_indicators = _parse_model(second_cached, IndicatorResponse)
        if second_indicators is not None:
            return second_indicators
        candles = await _load_candles_cached(cache, provider, symbol, interval, daily_range)
        indicators = IndicatorService().calculate(symbol, interval, candles)
        await cache.set(cache_key, _json_dump_model(indicators), ttl_seconds=_candles_cache_ttl(interval))
        return indicators

    return await _singleflight(cache_key, load)


async def _load_news_cached(
    cache: CacheRepository,
    provider: StockDataProvider,
    symbol: str,
) -> list[NewsItem]:
    cache_key = f"stocks:news:{symbol}"
    cached = await cache.get(cache_key)
    cached_news = _parse_models(cached, NewsItem)
    if cached_news is not None:
        return cached_news

    async def load() -> list[NewsItem]:
        second_cached = await cache.get(cache_key)
        second_news = _parse_models(second_cached, NewsItem)
        if second_news is not None:
            return second_news
        news = await run_in_threadpool(NewsService(provider).get_recent_news, symbol)
        await cache.set(cache_key, _json_dump_models(news), ttl_seconds=NEWS_CACHE_TTL_SECONDS)
        return news

    return await _singleflight(cache_key, load)


async def _load_web_news_cached(
    cache: CacheRepository,
    stock: StockIdentity,
    question: str,
) -> list[WebNewsSearchResult]:
    normalized_question = SearchService.normalize_query(question)
    cache_key = f"stocks:web-news:{stock.symbol}:{normalized_question or 'default'}"
    cached = await cache.get(cache_key)
    cached_web_news = _parse_models(cached, WebNewsSearchResult)
    if cached_web_news is not None:
        return cached_web_news

    async def load() -> list[WebNewsSearchResult]:
        second_cached = await cache.get(cache_key)
        second_web_news = _parse_models(second_cached, WebNewsSearchResult)
        if second_web_news is not None:
            return second_web_news
        web_news = await run_in_threadpool(WebNewsSearchService().search, stock.name, stock.symbol, normalized_question, 3)
        await cache.set(cache_key, _json_dump_models(web_news), ttl_seconds=WEB_NEWS_CACHE_TTL_SECONDS)
        return web_news

    return await _singleflight(cache_key, load)


async def _build_context(
    cache: CacheRepository,
    provider: StockDataProvider,
    symbol: str,
    interval: Interval,
    daily_range: DailyRange | None = None,
    question: str = "",
) -> dict[str, object]:
    stock = _resolve_stock_identity(provider, symbol)
    quote = await _load_quote_cached(cache, provider, symbol)
    candles = await _load_candles_cached(cache, provider, symbol, interval, daily_range)
    indicators = await _load_indicators_cached(cache, provider, symbol, interval, daily_range)
    news = await _load_news_cached(cache, provider, symbol)
    web_news = await _load_web_news_cached(cache, stock, question)
    return {
        "stock": stock.model_dump(by_alias=True),
        "quote": quote.model_dump(by_alias=True),
        "candles": [item.model_dump(by_alias=True) for item in candles],
        "indicators": indicators.model_dump(by_alias=True),
        "news": [item.model_dump(by_alias=True) for item in news],
        "webNews": [item.model_dump(by_alias=True) for item in web_news],
        "interval": interval,
        "range": daily_range,
    }


@router.get("/{symbol}/analysis", response_model=AnalysisResponse)
async def get_analysis(
    symbol: str,
    interval: Interval,
    range: DailyRange | None = Query(default=None),
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
    model=Depends(get_analysis_model),
) -> AnalysisResponse:
    daily_range = _normalize_daily_range(interval, range)
    cache_key = _analysis_cache_key(symbol, interval, daily_range)
    cached = await cache.get(cache_key)
    cached_analysis = _parse_model(cached, AnalysisResponse)
    if cached_analysis is not None:
        return cached_analysis

    stock = _resolve_stock_identity(provider, symbol)
    context = await _build_context(cache, provider, symbol, interval, daily_range)
    service = AnalysisService(
        context_loader=lambda requested_symbol, requested_interval: context,
        model=model,
    )
    result = service.analyze(symbol=symbol, interval=interval)
    response = AnalysisResponse(
        stock=stock,
        interval=interval,
        summary=str(result["summary"]),
        evidence=[str(item) for item in result["evidence"]],
        disclaimer=str(result["disclaimer"]),
        generatedAt=str(result["generatedAt"]),
        relevantNews=result.get("relevantNews", []),
    )
    await cache.set(cache_key, response.model_dump(by_alias=True, mode="json"), ttl_seconds=ANALYSIS_CACHE_TTL_SECONDS)
    return response


@router.post("/{symbol}/analysis/follow-up", response_model=AnalysisResponse)
async def post_follow_up(
    symbol: str,
    payload: FollowUpRequest,
    provider: StockDataProvider = Depends(get_stock_provider),
    cache: CacheRepository = Depends(get_cache_repository),
    model=Depends(get_analysis_model),
) -> AnalysisResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="question is required")

    daily_range = _normalize_daily_range(payload.interval, payload.range)
    stock = _resolve_stock_identity(provider, symbol)
    context = await _build_context(cache, provider, symbol, payload.interval, daily_range, question)
    service = AnalysisService(
        context_loader=lambda requested_symbol, requested_interval: context,
        model=model,
    )
    history = [
        FollowUpTurn.model_validate(item).model_dump(mode="json") if not isinstance(item, FollowUpTurn) else item.model_dump(mode="json")
        for item in payload.history
    ]
    result = service.follow_up(symbol=symbol, interval=payload.interval, question=question, history=history)
    response = AnalysisResponse(
        stock=stock,
        interval=payload.interval,
        summary=str(result["summary"]),
        evidence=[str(item) for item in result["evidence"]],
        disclaimer=str(result["disclaimer"]),
        generatedAt=str(result["generatedAt"]),
        relevantNews=result.get("relevantNews", []),
    )
    return response
