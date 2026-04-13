from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DailyRange = Literal["1y", "3y", "all"]


class StockIdentity(BaseModel):
    symbol: str
    name: str
    market: str
    exchange: str


class QuoteSnapshot(BaseModel):
    symbol: str
    price: float
    change: float
    change_percent: float = Field(alias="changePercent")
    turnover: float
    turnover_rate: float = Field(alias="turnoverRate")
    market_cap: float = Field(alias="marketCap")
    timestamp: datetime

    model_config = ConfigDict(populate_by_name=True)


class Candle(BaseModel):
    symbol: str
    interval: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float
    timestamp: datetime


class IndicatorPoint(BaseModel):
    timestamp: datetime
    ma5: float | None = None
    ma10: float | None = None
    ma20: float | None = None
    macd: float | None = None
    signal: float | None = None
    histogram: float | None = None
    rsi14: float | None = None


class IndicatorResponse(BaseModel):
    symbol: str
    interval: str
    points: list[IndicatorPoint]


class NewsItem(BaseModel):
    symbol: str
    title: str
    summary: str
    published_at: datetime = Field(alias="publishedAt")
    source: str
    url: str

    model_config = ConfigDict(populate_by_name=True)


# Compatibility placeholders for future analysis flow.
class AnalysisContext(BaseModel):
    stock: StockIdentity
    quote: QuoteSnapshot
    candles: list[Candle]
    indicators: IndicatorResponse
    news: list[NewsItem]
    interval: str
    generated_at: datetime = Field(alias="generatedAt")

    model_config = ConfigDict(populate_by_name=True)


class AnalysisRequest(BaseModel):
    stock: StockIdentity
    quote: QuoteSnapshot
    candles: list[Candle]
    indicators: IndicatorResponse
    news: list[NewsItem]
    interval: str
    question: str | None = None


class RelevantNewsItem(BaseModel):
    title: str
    summary: str
    source: str
    url: str
    symbol: str | None = None
    published_at: datetime | None = Field(default=None, alias="publishedAt")

    model_config = ConfigDict(populate_by_name=True)


class AnalysisResponse(BaseModel):
    stock: StockIdentity
    interval: str
    summary: str
    evidence: list[str]
    disclaimer: str
    generated_at: datetime = Field(alias="generatedAt")
    relevant_news: list[RelevantNewsItem] = Field(default_factory=list, alias="relevantNews")

    model_config = ConfigDict(populate_by_name=True)


class DetailCoreResponse(BaseModel):
    quote: QuoteSnapshot
    candles: list[Candle]
    indicators: IndicatorResponse


class FollowUpTurn(BaseModel):
    question: str
    answer: str


class WebNewsSearchResult(BaseModel):
    title: str
    summary: str
    source: str
    url: str


class FollowUpRequest(BaseModel):
    question: str
    interval: str
    range: DailyRange | None = None
    history: list[FollowUpTurn] = Field(default_factory=list)
