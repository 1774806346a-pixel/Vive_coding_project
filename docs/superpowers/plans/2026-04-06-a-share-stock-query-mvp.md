# A 股行情查询网站 MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first working MVP of the A-share stock query website with search, stock detail, multi-interval K-line charts, MA/MACD/RSI indicators, recent history, watchlist, and LangGraph-backed analysis plus follow-up questions.

**Architecture:** Use a split frontend/backend app. The `apps/api` FastAPI service owns provider access, caching, indicator calculation, news collection, and LangGraph orchestration. The `apps/web` Next.js app renders the user experience and stores history/watchlist locally while calling the API through typed client helpers.

**Tech Stack:** Next.js App Router, TypeScript, TanStack Query, Apache ECharts, FastAPI, Pydantic, pandas, AkShare provider adapter, Redis/in-memory cache, LangChain, LangGraph, pytest, Vitest, React Testing Library

---

## Current Status (Sprint 1 Frontend + P0 Cache)

### Completed

- Sprint 1 frontend fixes are completed:
  - latest indicator values are shown correctly
  - nullable indicator handling is aligned between API and UI
  - search debounce behavior is implemented
  - news list rendering is fixed on stock detail views
- P0 cache integration is completed:
  - singleton cache wiring is in place
  - route-level cache coverage is implemented for search / quote / candles / news
  - prewarm and serve cache-key alignment is implemented
  - backend cache integration and behavior are covered by tests

## Remaining Work (Outstanding Only)

1. **P0: Analytics/instrumentation**
   - Add request/latency/error instrumentation across key routes and UI flows (search, detail load, analysis, follow-up).
2. **P0: Minute-K failure fallback UX**
   - Add explicit degraded-state UX when 15m/30m/60m data fails (fallback messaging, retry, and safe default interval behavior).
3. **P1: Watchlist quote/change information**
   - Show latest price and change/change% on watchlist page, with predictable refresh behavior.
4. **P1: Indicators/analysis caching**
   - Add cache coverage for indicator and analysis responses with clear TTL strategy and invalidation boundaries.
5. **P1: Prewarm runtime/scheduler integration**
   - Integrate prewarm job into a runtime scheduler path (startup/cron/worker) and verify operational cadence.
6. **P2: Provider and observability follow-up**
   - Continue AkShare provider robustness checks and add observability follow-up for data-quality/source-failure diagnostics.

## Scope Check

This spec is broad, but the MVP is still one integrated product. Instead of splitting into separate plan files, this plan is organized as vertical slices so each task yields working, testable software and can be shipped independently.

## File Map

### Backend (`apps/api`)

- `pyproject.toml` - Python dependencies and pytest configuration
- `app/main.py` - FastAPI application factory and router registration
- `app/api/deps.py` - dependency injection for provider, cache, services, and LLM access
- `app/api/routes/health.py` - health endpoint
- `app/api/routes/stocks.py` - stock search, quote, candle, indicator, news, and analysis routes
- `app/core/settings.py` - environment-based configuration
- `app/core/cache.py` - cache contracts plus in-memory and Redis implementations
- `app/domain/models.py` - shared Pydantic request/response and internal data models
- `app/providers/base.py` - abstract provider interface
- `app/providers/akshare_provider.py` - first real free-data provider implementation
- `app/services/search_service.py` - search behavior over provider output
- `app/services/market_data_service.py` - quote and candle orchestration
- `app/services/indicator_service.py` - MA, MACD, RSI computation
- `app/services/news_service.py` - recent news retrieval and summarization
- `app/services/analysis_service.py` - default analysis and follow-up orchestration
- `app/ai/state.py` - LangGraph state schema
- `app/ai/graph.py` - LangGraph builder and node functions
- `app/jobs/prewarm_hot_symbols.py` - simple cache prewarm entrypoint
- `tests/` - backend tests grouped by route/service

### Frontend (`apps/web`)

- `app/layout.tsx` - global layout and provider wiring
- `app/page.tsx` - home/search page
- `app/stock/[symbol]/page.tsx` - stock detail route
- `app/watchlist/page.tsx` - watchlist page
- `components/providers.tsx` - TanStack Query provider
- `components/search-box.tsx` - homepage search interaction
- `components/recent-history.tsx` - recent history list
- `components/stock-header.tsx` - quote snapshot and watchlist action
- `components/candles-chart.tsx` - candlestick and volume chart
- `components/indicator-panel.tsx` - MACD / RSI display
- `components/analysis-card.tsx` - default analysis block with evidence
- `components/follow-up-chat.tsx` - follow-up Q&A under stock context
- `components/watchlist-table.tsx` - watchlist list rendering
- `lib/api.ts` - typed frontend API client
- `lib/types.ts` - shared frontend types
- `lib/storage.ts` - localStorage accessors for history and watchlist
- `lib/query-client.ts` - shared QueryClient factory
- `tests/` - frontend tests

## Task 1: Bootstrap the FastAPI service

**Files:**
- Create: `apps/api/pyproject.toml`
- Create: `apps/api/app/__init__.py`
- Create: `apps/api/app/main.py`
- Create: `apps/api/app/api/__init__.py`
- Create: `apps/api/app/api/routes/__init__.py`
- Create: `apps/api/app/api/routes/health.py`
- Test: `apps/api/tests/test_health.py`

- [ ] **Step 1: Write the failing health-check test**

```python
# apps/api/tests/test_health.py
from fastapi.testclient import TestClient

from app.main import app


def test_healthcheck_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd apps/api && python -m pytest tests/test_health.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'app'`

- [ ] **Step 3: Write the minimal FastAPI application**

```toml
# apps/api/pyproject.toml
[project]
name = "a-share-stock-api"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi",
  "uvicorn",
  "pydantic",
  "pydantic-settings",
  "httpx",
  "redis",
  "pandas",
  "akshare",
  "langchain",
  "langgraph",
]

[project.optional-dependencies]
dev = [
  "pytest",
  "pytest-asyncio",
]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

```python
# apps/api/app/main.py
from fastapi import FastAPI

from app.api.routes.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="A 股行情查询 API")
    app.include_router(health_router, prefix="/api")
    return app


app = create_app()
```

```python
# apps/api/app/api/routes/health.py
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
```

```python
# apps/api/app/__init__.py
```

```python
# apps/api/app/api/__init__.py
```

```python
# apps/api/app/api/routes/__init__.py
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `cd apps/api && python -m pytest tests/test_health.py -q`

Expected: PASS

- [ ] **Step 5: Commit the backend bootstrap**

```bash
git add apps/api/pyproject.toml apps/api/app/__init__.py apps/api/app/main.py apps/api/app/api/__init__.py apps/api/app/api/routes/__init__.py apps/api/app/api/routes/health.py apps/api/tests/test_health.py
git commit -m "feat: bootstrap FastAPI stock API"
```

## Task 2: Bootstrap the Next.js web app

**Files:**
- Create: `apps/web/` via scaffold
- Create: `apps/web/vitest.config.ts`
- Create: `apps/web/vitest.setup.ts`
- Modify: `apps/web/app/layout.tsx`
- Modify: `apps/web/app/page.tsx`
- Test: `apps/web/tests/home-page.test.tsx`

- [ ] **Step 1: Scaffold the Next.js app**

Run: `npx create-next-app@latest apps/web --ts --app --eslint --use-npm --no-src-dir --import-alias "@/*"`

Expected: the `apps/web` directory exists with a working App Router project

- [ ] **Step 2: Install the frontend test dependencies**

Run: `cd apps/web && npm install -D vitest jsdom @testing-library/react @testing-library/jest-dom @testing-library/user-event`

Expected: dev dependencies are added to `apps/web/package.json`

- [ ] **Step 3: Write the failing homepage test**

```tsx
// apps/web/tests/home-page.test.tsx
import { render, screen } from "@testing-library/react";

import HomePage from "../app/page";

describe("HomePage", () => {
  it("renders the A 股 search heading", () => {
    render(<HomePage />);

    expect(screen.getByRole("heading", { name: "A 股行情查询" })).toBeInTheDocument();
    expect(screen.getByText("搜索股票代码或简称，查看 K 线、指标与走势说明。")).toBeInTheDocument();
  });
});
```

- [ ] **Step 4: Run the test to verify it fails**

Run: `cd apps/web && npm exec vitest run tests/home-page.test.tsx`

Expected: FAIL because the scaffolded homepage does not render the required heading and subtitle

- [ ] **Step 5: Write the minimal homepage and Vitest setup**

```tsx
// apps/web/app/layout.tsx
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "A 股行情查询",
  description: "A 股股票查询、K 线、指标与 AI 走势说明",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
```

```tsx
// apps/web/app/page.tsx
export default function HomePage() {
  return (
    <main style={{ margin: "0 auto", maxWidth: 960, padding: "48px 24px" }}>
      <h1>A 股行情查询</h1>
      <p>搜索股票代码或简称，查看 K 线、指标与走势说明。</p>
    </main>
  );
}
```

```ts
// apps/web/vitest.config.ts
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    setupFiles: ["./vitest.setup.ts"],
    globals: true,
  },
});
```

```ts
// apps/web/vitest.setup.ts
import "@testing-library/jest-dom/vitest";
```

Run: `cd apps/web && npm pkg set scripts.test="vitest run" scripts.test:watch="vitest"`

Expected: package scripts include `test` and `test:watch`

- [ ] **Step 6: Run the test to verify it passes**

Run: `cd apps/web && npm run test -- tests/home-page.test.tsx`

Expected: PASS

- [ ] **Step 7: Commit the frontend bootstrap**

```bash
git add apps/web
git commit -m "feat: bootstrap Next.js frontend"
```

## Task 3: Implement backend search and quote slices with typed models

**Files:**
- Create: `apps/api/app/core/settings.py`
- Create: `apps/api/app/domain/models.py`
- Create: `apps/api/app/providers/base.py`
- Create: `apps/api/app/api/deps.py`
- Create: `apps/api/app/services/search_service.py`
- Create: `apps/api/app/services/market_data_service.py`
- Create: `apps/api/app/api/routes/stocks.py`
- Modify: `apps/api/app/main.py`
- Test: `apps/api/tests/test_stock_search_api.py`
- Test: `apps/api/tests/test_stock_quote_api.py`

- [ ] **Step 1: Write the failing search and quote tests**

```python
# apps/api/tests/test_stock_search_api.py
from fastapi.testclient import TestClient

from app.api.deps import get_stock_provider
from app.domain.models import QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        return [StockIdentity(symbol="000001", name="平安银行", market="A股", exchange="SZ")]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    def get_candles(self, symbol: str, interval: str):
        raise NotImplementedError

    def get_recent_news(self, symbol: str):
        raise NotImplementedError


def test_search_returns_stock_results() -> None:
    app.dependency_overrides[get_stock_provider] = lambda: FakeProvider()
    client = TestClient(app)

    response = client.get("/api/stocks/search", params={"q": "平安"})

    assert response.status_code == 200
    assert response.json() == [
        {"symbol": "000001", "name": "平安银行", "market": "A股", "exchange": "SZ"}
    ]
```

```python
# apps/api/tests/test_stock_quote_api.py
from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_stock_provider
from app.domain.models import QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        raise NotImplementedError

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return QuoteSnapshot(
            symbol=symbol,
            price=12.34,
            change=0.23,
            changePercent=1.9,
            turnover=345678901.0,
            turnoverRate=2.4,
            marketCap=12345678900.0,
            timestamp=datetime(2026, 4, 6, 15, 0, 0),
        )

    def get_candles(self, symbol: str, interval: str):
        raise NotImplementedError

    def get_recent_news(self, symbol: str):
        raise NotImplementedError


def test_quote_returns_snapshot() -> None:
    app.dependency_overrides[get_stock_provider] = lambda: FakeProvider()
    client = TestClient(app)

    response = client.get("/api/stocks/000001/quote")

    assert response.status_code == 200
    assert response.json()["symbol"] == "000001"
    assert response.json()["price"] == 12.34
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd apps/api && python -m pytest tests/test_stock_search_api.py tests/test_stock_quote_api.py -q`

Expected: FAIL because the provider dependency, data models, and `/api/stocks/...` routes do not exist

- [ ] **Step 3: Write the shared models, dependency layer, services, and routes**

```python
# apps/api/app/core/settings.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "A 股行情查询 API"
    cache_backend: str = "memory"
    redis_url: str = "redis://localhost:6379/0"
    llm_provider: str = "deepseek"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
```

```python
# apps/api/app/domain/models.py
from datetime import datetime

from pydantic import BaseModel, Field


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

    model_config = {"populate_by_name": True}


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


class NewsItem(BaseModel):
    symbol: str
    title: str
    summary: str
    published_at: datetime = Field(alias="publishedAt")
    source: str
    url: str

    model_config = {"populate_by_name": True}
```

```python
# apps/api/app/providers/base.py
from abc import ABC, abstractmethod

from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity


class StockDataProvider(ABC):
    @abstractmethod
    def search_stocks(self, query: str) -> list[StockIdentity]:
        raise NotImplementedError

    @abstractmethod
    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    @abstractmethod
    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        raise NotImplementedError

    @abstractmethod
    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        raise NotImplementedError
```

```python
# apps/api/app/api/deps.py
from fastapi import HTTPException

from app.providers.base import StockDataProvider


def get_stock_provider() -> StockDataProvider:
    raise HTTPException(status_code=503, detail="Stock provider not configured")
```

```python
# apps/api/app/services/search_service.py
from app.domain.models import StockIdentity
from app.providers.base import StockDataProvider


class SearchService:
    def __init__(self, provider: StockDataProvider) -> None:
        self.provider = provider

    def search(self, query: str) -> list[StockIdentity]:
        return self.provider.search_stocks(query=query)
```

```python
# apps/api/app/services/market_data_service.py
from app.domain.models import QuoteSnapshot
from app.providers.base import StockDataProvider


class MarketDataService:
    def __init__(self, provider: StockDataProvider) -> None:
        self.provider = provider

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return self.provider.get_quote(symbol=symbol)
```

```python
# apps/api/app/api/routes/stocks.py
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_stock_provider
from app.domain.models import QuoteSnapshot, StockIdentity
from app.providers.base import StockDataProvider
from app.services.market_data_service import MarketDataService
from app.services.search_service import SearchService

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search", response_model=list[StockIdentity])
def search_stocks(
    q: str = Query(min_length=1),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[StockIdentity]:
    return SearchService(provider=provider).search(query=q)


@router.get("/{symbol}/quote", response_model=QuoteSnapshot)
def get_stock_quote(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
) -> QuoteSnapshot:
    return MarketDataService(provider=provider).get_quote(symbol=symbol)
```

```python
# apps/api/app/main.py
from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.stocks import router as stocks_router


def create_app() -> FastAPI:
    app = FastAPI(title="A 股行情查询 API")
    app.include_router(health_router, prefix="/api")
    app.include_router(stocks_router, prefix="/api")
    return app


app = create_app()
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd apps/api && python -m pytest tests/test_stock_search_api.py tests/test_stock_quote_api.py -q`

Expected: PASS

- [ ] **Step 5: Commit the search and quote slice**

```bash
git add apps/api/app/core/settings.py apps/api/app/domain/models.py apps/api/app/providers/base.py apps/api/app/api/deps.py apps/api/app/services/search_service.py apps/api/app/services/market_data_service.py apps/api/app/api/routes/stocks.py apps/api/app/main.py apps/api/tests/test_stock_search_api.py apps/api/tests/test_stock_quote_api.py
git commit -m "feat: add stock search and quote API"
```

## Task 4: Add candle and indicator APIs

**Files:**
- Modify: `apps/api/app/domain/models.py`
- Modify: `apps/api/app/services/market_data_service.py`
- Create: `apps/api/app/services/indicator_service.py`
- Modify: `apps/api/app/api/routes/stocks.py`
- Test: `apps/api/tests/test_stock_candles_api.py`
- Test: `apps/api/tests/test_indicator_service.py`

- [ ] **Step 1: Write the failing candle and indicator tests**

```python
# apps/api/tests/test_stock_candles_api.py
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.api.deps import get_stock_provider
from app.domain.models import Candle, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        raise NotImplementedError

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        base = datetime(2026, 4, 1, 9, 30)
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=10 + idx,
                high=10.5 + idx,
                low=9.5 + idx,
                close=10.2 + idx,
                volume=1000 + idx,
                amount=10000 + idx,
                timestamp=base + timedelta(days=idx),
            )
            for idx in range(5)
        ]

    def get_recent_news(self, symbol: str):
        raise NotImplementedError


def test_candles_returns_requested_interval() -> None:
    app.dependency_overrides[get_stock_provider] = lambda: FakeProvider()
    client = TestClient(app)

    response = client.get("/api/stocks/000001/candles", params={"interval": "1d"})

    assert response.status_code == 200
    assert len(response.json()) == 5
    assert response.json()[0]["interval"] == "1d"
```

```python
# apps/api/tests/test_indicator_service.py
from datetime import datetime, timedelta

from app.domain.models import Candle
from app.services.indicator_service import IndicatorService


def test_indicator_service_returns_expected_shapes() -> None:
    candles = [
        Candle(
            symbol="000001",
            interval="1d",
            open=float(idx),
            high=float(idx) + 1,
            low=float(idx) - 1,
            close=float(idx),
            volume=1000.0 + idx,
            amount=10000.0 + idx,
            timestamp=datetime(2026, 3, 1) + timedelta(days=idx),
        )
        for idx in range(1, 31)
    ]

    series = IndicatorService().build(candles)

    assert len(series.points) == 30
    assert series.points[-1].ma5 == 28.0
    assert series.points[-1].rsi14 is not None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd apps/api && python -m pytest tests/test_stock_candles_api.py tests/test_indicator_service.py -q`

Expected: FAIL because the candle route and indicator service do not exist

- [ ] **Step 3: Implement candle and indicator support**

```python
# apps/api/app/domain/models.py
from datetime import datetime

from pydantic import BaseModel, Field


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
    model_config = {"populate_by_name": True}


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
    model_config = {"populate_by_name": True}
```

```python
# apps/api/app/services/market_data_service.py
from app.domain.models import Candle, QuoteSnapshot
from app.providers.base import StockDataProvider


class MarketDataService:
    def __init__(self, provider: StockDataProvider) -> None:
        self.provider = provider

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return self.provider.get_quote(symbol=symbol)

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        return self.provider.get_candles(symbol=symbol, interval=interval)
```

```python
# apps/api/app/services/indicator_service.py
import pandas as pd

from app.domain.models import Candle, IndicatorPoint, IndicatorResponse


class IndicatorService:
    def build(self, candles: list[Candle]) -> IndicatorResponse:
        frame = pd.DataFrame([c.model_dump() for c in candles]).sort_values("timestamp")
        close = frame["close"]

        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        delta = close.diff()
        gains = delta.clip(lower=0).rolling(window=14).mean()
        losses = (-delta.clip(upper=0)).rolling(window=14).mean()
        rs = gains / losses.replace(0, pd.NA)
        rsi14 = 100 - (100 / (1 + rs))

        points = [
            IndicatorPoint(
                timestamp=row.timestamp,
                ma5=None if pd.isna(row.ma5) else float(row.ma5),
                ma10=None if pd.isna(row.ma10) else float(row.ma10),
                ma20=None if pd.isna(row.ma20) else float(row.ma20),
                macd=None if pd.isna(row.macd) else float(row.macd),
                signal=None if pd.isna(row.signal) else float(row.signal),
                histogram=None if pd.isna(row.histogram) else float(row.histogram),
                rsi14=None if pd.isna(row.rsi14) else float(row.rsi14),
            )
            for row in frame.assign(
                ma5=close.rolling(window=5).mean(),
                ma10=close.rolling(window=10).mean(),
                ma20=close.rolling(window=20).mean(),
                macd=macd,
                signal=signal,
                histogram=macd - signal,
                rsi14=rsi14,
            ).itertuples()
        ]

        return IndicatorResponse(symbol=candles[0].symbol, interval=candles[0].interval, points=points)
```

```python
# apps/api/app/api/routes/stocks.py
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_stock_provider
from app.domain.models import Candle, IndicatorResponse, QuoteSnapshot, StockIdentity
from app.providers.base import StockDataProvider
from app.services.indicator_service import IndicatorService
from app.services.market_data_service import MarketDataService
from app.services.search_service import SearchService

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search", response_model=list[StockIdentity])
def search_stocks(
    q: str = Query(min_length=1),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[StockIdentity]:
    return SearchService(provider=provider).search(query=q)


@router.get("/{symbol}/quote", response_model=QuoteSnapshot)
def get_stock_quote(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
) -> QuoteSnapshot:
    return MarketDataService(provider=provider).get_quote(symbol=symbol)


@router.get("/{symbol}/candles", response_model=list[Candle])
def get_stock_candles(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[Candle]:
    return MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)


@router.get("/{symbol}/indicators", response_model=IndicatorResponse)
def get_stock_indicators(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> IndicatorResponse:
    candles = MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)
    return IndicatorService().build(candles)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd apps/api && python -m pytest tests/test_stock_candles_api.py tests/test_indicator_service.py -q`

Expected: PASS

- [ ] **Step 5: Commit the candle and indicator slice**

```bash
git add apps/api/app/domain/models.py apps/api/app/services/market_data_service.py apps/api/app/services/indicator_service.py apps/api/app/api/routes/stocks.py apps/api/tests/test_stock_candles_api.py apps/api/tests/test_indicator_service.py
git commit -m "feat: add candle and indicator APIs"
```

## Task 5: Implement the real AkShare provider and news retrieval

**Files:**
- Create: `apps/api/app/providers/akshare_provider.py`
- Modify: `apps/api/app/api/deps.py`
- Modify: `apps/api/app/services/search_service.py`
- Create: `apps/api/app/services/news_service.py`
- Modify: `apps/api/app/api/routes/stocks.py`
- Test: `apps/api/tests/test_akshare_provider.py`
- Test: `apps/api/tests/test_stock_news_api.py`

- [ ] **Step 1: Write the failing provider and news tests**

```python
# apps/api/tests/test_akshare_provider.py
from datetime import datetime
from unittest.mock import patch

import pandas as pd

from app.providers.akshare_provider import AkshareStockProvider


@patch("app.providers.akshare_provider.ak.stock_info_a_code_name")
@patch("app.providers.akshare_provider.ak.stock_zh_a_spot_em")
def test_akshare_provider_maps_search_and_quote(mock_spot, mock_codes) -> None:
    mock_codes.return_value = pd.DataFrame([{"code": "000001", "name": "平安银行"}])
    mock_spot.return_value = pd.DataFrame(
        [
            {
                "代码": "000001",
                "名称": "平安银行",
                "最新价": 12.34,
                "涨跌额": 0.23,
                "涨跌幅": 1.9,
                "成交额": 345678901.0,
                "换手率": 2.4,
                "总市值": 12345678900.0,
            }
        ]
    )

    provider = AkshareStockProvider(now_factory=lambda: datetime(2026, 4, 6, 15, 0, 0))

    assert provider.search_stocks("平安")[0].symbol == "000001"
    assert provider.get_quote("000001").price == 12.34
```

```python
# apps/api/tests/test_stock_news_api.py
from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_stock_provider
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        raise NotImplementedError

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        raise NotImplementedError

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        raise NotImplementedError

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return [
            NewsItem(
                symbol=symbol,
                title="平安银行披露季度业绩",
                summary="公司披露季度业绩并提到零售业务恢复。",
                publishedAt=datetime(2026, 4, 6, 10, 0, 0),
                source="东方财富",
                url="https://example.com/news",
            )
        ]


def test_news_endpoint_returns_recent_news() -> None:
    app.dependency_overrides[get_stock_provider] = lambda: FakeProvider()
    client = TestClient(app)

    response = client.get("/api/stocks/000001/news")

    assert response.status_code == 200
    assert response.json()[0]["title"] == "平安银行披露季度业绩"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd apps/api && python -m pytest tests/test_akshare_provider.py tests/test_stock_news_api.py -q`

Expected: FAIL because the real provider and news route do not exist

- [ ] **Step 3: Implement the AkShare provider and news service**

```python
# apps/api/app/providers/akshare_provider.py
from collections.abc import Callable
from datetime import datetime

import akshare as ak

from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.providers.base import StockDataProvider


INTERVAL_TO_AK = {"1d": "daily", "15m": "15", "30m": "30", "60m": "60"}


class AkshareStockProvider(StockDataProvider):
    def __init__(self, now_factory: Callable[[], datetime] | None = None) -> None:
        self.now_factory = now_factory or datetime.now

    def search_stocks(self, query: str) -> list[StockIdentity]:
        frame = ak.stock_info_a_code_name()
        matched = frame[frame["name"].str.contains(query, na=False) | frame["code"].str.contains(query, na=False)]
        return [
            StockIdentity(symbol=row.code, name=row.name, market="A股", exchange="SH" if str(row.code).startswith("6") else "SZ")
            for row in matched.head(20).itertuples()
        ]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        frame = ak.stock_zh_a_spot_em()
        row = frame.loc[frame["代码"] == symbol].iloc[0]
        return QuoteSnapshot(
            symbol=symbol,
            price=float(row["最新价"]),
            change=row["涨跌额"],
            changePercent=row["涨跌幅"],
            turnover=float(row["成交额"]),
            turnoverRate=float(row["换手率"]),
            marketCap=float(row["总市值"]),
            timestamp=self.now_factory(),
        )

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        if interval == "1d":
            frame = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="")
            return [
                Candle(
                    symbol=symbol,
                    interval="1d",
                    open=float(row.开盘),
                    high=float(row.最高),
                    low=float(row.最低),
                    close=float(row.收盘),
                    volume=float(row.成交量),
                    amount=float(row.成交额),
                    timestamp=datetime.fromisoformat(str(row.日期)),
                )
                for row in frame.tail(240).itertuples()
            ]

        frame = ak.stock_zh_a_hist_min_em(
            symbol=symbol,
            start_date="2026-01-01 09:30:00",
            end_date=self.now_factory().strftime("%Y-%m-%d %H:%M:%S"),
            period=INTERVAL_TO_AK[interval],
            adjust="",
        )
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=float(row.开盘),
                high=float(row.最高),
                low=float(row.最低),
                close=float(row.收盘),
                volume=float(row.成交量),
                amount=float(row.成交额),
                timestamp=datetime.fromisoformat(str(row.时间)),
            )
            for row in frame.itertuples()
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        frame = ak.stock_news_em(symbol=symbol)
        trimmed = frame.head(10)
        return [
            NewsItem(
                symbol=symbol,
                title=str(row.新闻标题),
                summary=str(row.新闻内容)[:180],
                publishedAt=datetime.fromisoformat(str(row.发布时间)),
                source=str(row.文章来源),
                url=str(row.新闻链接),
            )
            for row in trimmed.itertuples()
        ]
```

```python
# apps/api/app/api/deps.py
from fastapi import HTTPException

from app.providers.akshare_provider import AkshareStockProvider
from app.providers.base import StockDataProvider


def get_stock_provider() -> StockDataProvider:
    try:
        return AkshareStockProvider()
    except Exception as exc:  # pragma: no cover - defensive guard
        raise HTTPException(status_code=503, detail="Stock provider unavailable") from exc
```

```python
# apps/api/app/services/search_service.py
from app.domain.models import StockIdentity
from app.providers.base import StockDataProvider


class SearchService:
    def __init__(self, provider: StockDataProvider) -> None:
        self.provider = provider

    def search(self, query: str) -> list[StockIdentity]:
        return self.provider.search_stocks(query=query.strip())
```

```python
# apps/api/app/services/news_service.py
from app.domain.models import NewsItem
from app.providers.base import StockDataProvider


class NewsService:
    def __init__(self, provider: StockDataProvider) -> None:
        self.provider = provider

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return self.provider.get_recent_news(symbol=symbol)
```

```python
# apps/api/app/api/routes/stocks.py
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_stock_provider
from app.domain.models import Candle, IndicatorResponse, NewsItem, QuoteSnapshot, StockIdentity
from app.providers.base import StockDataProvider
from app.services.indicator_service import IndicatorService
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.search_service import SearchService

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search", response_model=list[StockIdentity])
def search_stocks(
    q: str = Query(min_length=1),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[StockIdentity]:
    return SearchService(provider=provider).search(query=q)


@router.get("/{symbol}/quote", response_model=QuoteSnapshot)
def get_stock_quote(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
) -> QuoteSnapshot:
    return MarketDataService(provider=provider).get_quote(symbol=symbol)


@router.get("/{symbol}/candles", response_model=list[Candle])
def get_stock_candles(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[Candle]:
    return MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)


@router.get("/{symbol}/indicators", response_model=IndicatorResponse)
def get_stock_indicators(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> IndicatorResponse:
    candles = MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)
    return IndicatorService().build(candles)


@router.get("/{symbol}/news", response_model=list[NewsItem])
def get_stock_news(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[NewsItem]:
    return NewsService(provider=provider).get_recent_news(symbol=symbol)
```

Note: build the provider behind the adapter abstraction, but do not treat AkShare as a permanent production source until its source terms and stability are validated for the intended release model.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd apps/api && python -m pytest tests/test_akshare_provider.py tests/test_stock_news_api.py -q`

Expected: PASS

- [ ] **Step 5: Commit the provider and news slice**

```bash
git add apps/api/app/providers/akshare_provider.py apps/api/app/api/deps.py apps/api/app/services/search_service.py apps/api/app/services/news_service.py apps/api/app/api/routes/stocks.py apps/api/tests/test_akshare_provider.py apps/api/tests/test_stock_news_api.py
git commit -m "feat: add AkShare provider and news API"
```

## Task 6: Implement LangGraph-backed analysis and follow-up APIs

**Files:**
- Modify: `apps/api/app/domain/models.py`
- Create: `apps/api/app/ai/state.py`
- Create: `apps/api/app/ai/graph.py`
- Create: `apps/api/app/services/analysis_service.py`
- Modify: `apps/api/app/api/routes/stocks.py`
- Modify: `apps/api/app/api/deps.py`
- Test: `apps/api/tests/test_analysis_service.py`
- Test: `apps/api/tests/test_stock_analysis_api.py`

- [ ] **Step 1: Write the failing analysis tests**

```python
# apps/api/tests/test_analysis_service.py
from datetime import datetime

from app.domain.models import AnalysisRequest, Candle, IndicatorPoint, IndicatorResponse, NewsItem, QuoteSnapshot, StockIdentity
from app.services.analysis_service import AnalysisService


class FakeAnalysisModel:
    def invoke(self, messages):
        return type("LLMResponse", (), {"content": "最近走势偏强，量价配合改善，但仍需留意消息持续性。"})()


def test_analysis_service_returns_guarded_summary() -> None:
    request = AnalysisRequest(
        stock=StockIdentity(symbol="000001", name="平安银行", market="A股", exchange="SZ"),
        quote=QuoteSnapshot(
            symbol="000001",
            price=12.34,
            change=0.23,
            changePercent=1.9,
            turnover=345678901.0,
            turnoverRate=2.4,
            marketCap=12345678900.0,
            timestamp=datetime(2026, 4, 6, 15, 0, 0),
        ),
        candles=[
            Candle(
                symbol="000001",
                interval="1d",
                open=12.0,
                high=12.5,
                low=11.8,
                close=12.34,
                volume=123456.0,
                amount=654321.0,
                timestamp=datetime(2026, 4, 6, 15, 0, 0),
            )
        ],
        indicators=IndicatorResponse(
            symbol="000001",
            interval="1d",
            points=[
                IndicatorPoint(
                    timestamp=datetime(2026, 4, 6, 15, 0, 0),
                    ma5=12.1,
                    ma10=11.9,
                    ma20=11.5,
                    macd=0.2,
                    signal=0.15,
                    histogram=0.05,
                    rsi14=61.0,
                )
            ],
        ),
        news=[
            NewsItem(
                symbol="000001",
                title="平安银行披露季度业绩",
                summary="零售业务恢复，市场关注息差变化。",
                publishedAt=datetime(2026, 4, 6, 10, 0, 0),
                source="东方财富",
                url="https://example.com/news",
            )
        ],
        interval="1d",
        question=None,
    )

    response = AnalysisService(model=FakeAnalysisModel()).summarize(request)

    assert "不构成投资建议" in response.disclaimer
    assert "最近走势偏强" in response.summary
```

```python
# apps/api/tests/test_stock_analysis_api.py
from datetime import datetime

from fastapi.testclient import TestClient

from app.api.deps import get_stock_provider
from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.main import app
from app.providers.base import StockDataProvider


class FakeProvider(StockDataProvider):
    def search_stocks(self, query: str) -> list[StockIdentity]:
        return [StockIdentity(symbol="000001", name="平安银行", market="A股", exchange="SZ")]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        return QuoteSnapshot(
            symbol=symbol,
            price=12.34,
            change=0.23,
            changePercent=1.9,
            turnover=345678901.0,
            turnoverRate=2.4,
            marketCap=12345678900.0,
            timestamp=datetime(2026, 4, 6, 15, 0, 0),
        )

    def get_candles(self, symbol: str, interval: str) -> list[Candle]:
        return [
            Candle(
                symbol=symbol,
                interval=interval,
                open=12.0,
                high=12.5,
                low=11.8,
                close=12.34,
                volume=123456.0,
                amount=654321.0,
                timestamp=datetime(2026, 4, 6, 15, 0, 0),
            )
        ]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        return [
            NewsItem(
                symbol=symbol,
                title="平安银行披露季度业绩",
                summary="零售业务恢复，市场关注息差变化。",
                publishedAt=datetime(2026, 4, 6, 10, 0, 0),
                source="东方财富",
                url="https://example.com/news",
            )
        ]


def test_analysis_endpoint_returns_summary() -> None:
    app.dependency_overrides[get_stock_provider] = lambda: FakeProvider()
    client = TestClient(app)

    response = client.get("/api/stocks/000001/analysis", params={"interval": "1d"})

    assert response.status_code == 200
    assert "summary" in response.json()
    assert response.json()["stock"]["symbol"] == "000001"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd apps/api && python -m pytest tests/test_analysis_service.py tests/test_stock_analysis_api.py -q`

Expected: FAIL because the analysis models, service, and routes do not exist

- [ ] **Step 3: Implement the LangGraph analysis flow**

```python
# apps/api/app/domain/models.py
from datetime import datetime

from pydantic import BaseModel, Field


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
    model_config = {"populate_by_name": True}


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
    model_config = {"populate_by_name": True}


class AnalysisRequest(BaseModel):
    stock: StockIdentity
    quote: QuoteSnapshot
    candles: list[Candle]
    indicators: IndicatorResponse
    news: list[NewsItem]
    interval: str
    question: str | None = None


class AnalysisResponse(BaseModel):
    stock: StockIdentity
    interval: str
    summary: str
    evidence: list[str]
    disclaimer: str
    generated_at: datetime = Field(alias="generatedAt")
    model_config = {"populate_by_name": True}


class FollowUpRequest(BaseModel):
    question: str
    interval: str
```

```python
# apps/api/app/ai/state.py
from typing import TypedDict

from app.domain.models import AnalysisRequest


class AnalysisState(TypedDict, total=False):
    request: AnalysisRequest
    evidence_lines: list[str]
    prompt: str
    summary: str
```

```python
# apps/api/app/ai/graph.py
from langgraph.graph import END, START, StateGraph

from app.ai.state import AnalysisState


def build_prompt(state: AnalysisState) -> AnalysisState:
    request = state["request"]
    latest_indicator = request.indicators.points[-1]
    evidence_lines = [
        f"股票: {request.stock.name}({request.stock.symbol})",
        f"周期: {request.interval}",
        f"最新价: {request.quote.price}, 涨跌幅: {request.quote.change_percent}%",
        f"MA5/MA10/MA20: {latest_indicator.ma5}/{latest_indicator.ma10}/{latest_indicator.ma20}",
        f"MACD/Signal/Hist: {latest_indicator.macd}/{latest_indicator.signal}/{latest_indicator.histogram}",
        f"RSI14: {latest_indicator.rsi14}",
    ]
    evidence_lines.extend([f"新闻: {item.title}" for item in request.news[:3]])
    question = request.question or "请总结近期走势、可能原因和需要注意的风险。"
    prompt = "\n".join(evidence_lines + [f"问题: {question}", "要求: 不构成投资建议。"])
    return {"evidence_lines": evidence_lines, "prompt": prompt}


def finalize_response(state: AnalysisState) -> AnalysisState:
    summary = state["summary"].replace("建议买入", "不构成投资建议").replace("建议卖出", "不构成投资建议")
    return {"summary": summary}


def create_analysis_graph(model):
    def call_model(state: AnalysisState) -> AnalysisState:
        response = model.invoke(state["prompt"])
        return {"summary": getattr(response, "content", str(response))}

    graph = StateGraph(AnalysisState)
    graph.add_node("build_prompt", build_prompt)
    graph.add_node("call_model", call_model)
    graph.add_node("finalize_response", finalize_response)
    graph.add_edge(START, "build_prompt")
    graph.add_edge("build_prompt", "call_model")
    graph.add_edge("call_model", "finalize_response")
    graph.add_edge("finalize_response", END)
    return graph.compile()
```

```python
# apps/api/app/services/analysis_service.py
from datetime import datetime

from app.ai.graph import create_analysis_graph
from app.domain.models import AnalysisRequest, AnalysisResponse


class AnalysisService:
    def __init__(self, model) -> None:
        self.graph = create_analysis_graph(model=model)

    def summarize(self, request: AnalysisRequest) -> AnalysisResponse:
        state = self.graph.invoke({"request": request})
        return AnalysisResponse(
            stock=request.stock,
            interval=request.interval,
            summary=state["summary"],
            evidence=state["evidence_lines"],
            disclaimer="以下内容基于公开市场数据生成，仅用于辅助理解，不构成投资建议。",
            generatedAt=datetime.now(),
        )
```

```python
# apps/api/app/api/deps.py
from fastapi import HTTPException
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from app.providers.akshare_provider import AkshareStockProvider
from app.providers.base import StockDataProvider


def get_stock_provider() -> StockDataProvider:
    try:
        return AkshareStockProvider()
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=503, detail="Stock provider unavailable") from exc


def get_llm() -> BaseChatModel:
    return init_chat_model(model="deepseek-chat")
```

```python
# apps/api/app/api/routes/stocks.py
from fastapi import APIRouter, Depends, Query
from langchain_core.language_models.chat_models import BaseChatModel

from app.api.deps import get_llm, get_stock_provider
from app.domain.models import AnalysisRequest, AnalysisResponse, Candle, FollowUpRequest, IndicatorResponse, NewsItem, QuoteSnapshot, StockIdentity
from app.providers.base import StockDataProvider
from app.services.analysis_service import AnalysisService
from app.services.indicator_service import IndicatorService
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.search_service import SearchService

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search", response_model=list[StockIdentity])
def search_stocks(
    q: str = Query(min_length=1),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[StockIdentity]:
    return SearchService(provider=provider).search(query=q)


@router.get("/{symbol}/quote", response_model=QuoteSnapshot)
def get_stock_quote(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
) -> QuoteSnapshot:
    return MarketDataService(provider=provider).get_quote(symbol=symbol)


@router.get("/{symbol}/candles", response_model=list[Candle])
def get_stock_candles(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[Candle]:
    return MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)


@router.get("/{symbol}/indicators", response_model=IndicatorResponse)
def get_stock_indicators(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
) -> IndicatorResponse:
    candles = MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)
    return IndicatorService().build(candles)


@router.get("/{symbol}/news", response_model=list[NewsItem])
def get_stock_news(
    symbol: str,
    provider: StockDataProvider = Depends(get_stock_provider),
) -> list[NewsItem]:
    return NewsService(provider=provider).get_recent_news(symbol=symbol)


@router.get("/{symbol}/analysis", response_model=AnalysisResponse)
def get_stock_analysis(
    symbol: str,
    interval: str = Query(pattern="^(1d|15m|30m|60m)$"),
    provider: StockDataProvider = Depends(get_stock_provider),
    model: BaseChatModel = Depends(get_llm),
) -> AnalysisResponse:
    search_result = SearchService(provider=provider).search(query=symbol)[0]
    quote = MarketDataService(provider=provider).get_quote(symbol=symbol)
    candles = MarketDataService(provider=provider).get_candles(symbol=symbol, interval=interval)
    indicators = IndicatorService().build(candles)
    news = NewsService(provider=provider).get_recent_news(symbol=symbol)
    request = AnalysisRequest(
        stock=search_result,
        quote=quote,
        candles=candles,
        indicators=indicators,
        news=news,
        interval=interval,
    )
    return AnalysisService(model=model).summarize(request)


@router.post("/{symbol}/analysis/follow-up", response_model=AnalysisResponse)
def post_stock_analysis_follow_up(
    symbol: str,
    payload: FollowUpRequest,
    provider: StockDataProvider = Depends(get_stock_provider),
    model: BaseChatModel = Depends(get_llm),
) -> AnalysisResponse:
    search_result = SearchService(provider=provider).search(query=symbol)[0]
    quote = MarketDataService(provider=provider).get_quote(symbol=symbol)
    candles = MarketDataService(provider=provider).get_candles(symbol=symbol, interval=payload.interval)
    indicators = IndicatorService().build(candles)
    news = NewsService(provider=provider).get_recent_news(symbol=symbol)
    request = AnalysisRequest(
        stock=search_result,
        quote=quote,
        candles=candles,
        indicators=indicators,
        news=news,
        interval=payload.interval,
        question=payload.question,
    )
    return AnalysisService(model=model).summarize(request)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd apps/api && python -m pytest tests/test_analysis_service.py tests/test_stock_analysis_api.py -q`

Expected: PASS

- [ ] **Step 5: Commit the analysis slice**

```bash
git add apps/api/app/domain/models.py apps/api/app/ai/state.py apps/api/app/ai/graph.py apps/api/app/services/analysis_service.py apps/api/app/api/routes/stocks.py apps/api/app/api/deps.py apps/api/tests/test_analysis_service.py apps/api/tests/test_stock_analysis_api.py
git commit -m "feat: add LangGraph stock analysis APIs"
```

## Task 7: Add cache support and cache prewarm job

**Files:**
- Create: `apps/api/app/core/cache.py`
- Modify: `apps/api/app/api/deps.py`
- Create: `apps/api/app/jobs/prewarm_hot_symbols.py`
- Test: `apps/api/tests/test_cache_repository.py`
- Test: `apps/api/tests/test_prewarm_hot_symbols.py`

- [ ] **Step 1: Write the failing cache tests**

```python
# apps/api/tests/test_cache_repository.py
import time

from app.core.cache import InMemoryCacheRepository


def test_in_memory_cache_expires_values() -> None:
    cache = InMemoryCacheRepository()
    cache.set("quote:000001", {"price": 12.34}, ttl_seconds=1)

    assert cache.get("quote:000001") == {"price": 12.34}
    time.sleep(1.1)
    assert cache.get("quote:000001") is None
```

```python
# apps/api/tests/test_prewarm_hot_symbols.py
from app.jobs.prewarm_hot_symbols import build_hot_symbols


def test_build_hot_symbols_merges_seed_and_recent_symbols() -> None:
    result = build_hot_symbols(seed_symbols=["000001", "600519"], recent_symbols=["000001", "300750"])

    assert result == ["000001", "600519", "300750"]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd apps/api && python -m pytest tests/test_cache_repository.py tests/test_prewarm_hot_symbols.py -q`

Expected: FAIL because the cache and prewarm modules do not exist

- [ ] **Step 3: Implement the cache repository and prewarm job**

```python
# apps/api/app/core/cache.py
import json
import time
from abc import ABC, abstractmethod

from redis import Redis


class CacheRepository(ABC):
    @abstractmethod
    def get(self, key: str):
        raise NotImplementedError

    @abstractmethod
    def set(self, key: str, value, ttl_seconds: int) -> None:
        raise NotImplementedError


class InMemoryCacheRepository(CacheRepository):
    def __init__(self) -> None:
        self._items: dict[str, tuple[float, object]] = {}

    def get(self, key: str):
        stored = self._items.get(key)
        if stored is None:
            return None
        expires_at, value = stored
        if expires_at < time.time():
            self._items.pop(key, None)
            return None
        return value

    def set(self, key: str, value, ttl_seconds: int) -> None:
        self._items[key] = (time.time() + ttl_seconds, value)


class RedisCacheRepository(CacheRepository):
    def __init__(self, redis_client: Redis) -> None:
        self.redis = redis_client

    def get(self, key: str):
        payload = self.redis.get(key)
        if payload is None:
            return None
        return json.loads(payload)

    def set(self, key: str, value, ttl_seconds: int) -> None:
        self.redis.setex(key, ttl_seconds, json.dumps(value, default=str))
```

```python
# apps/api/app/api/deps.py
from fastapi import HTTPException
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from redis import Redis

from app.core.cache import CacheRepository, InMemoryCacheRepository, RedisCacheRepository
from app.core.settings import settings
from app.providers.akshare_provider import AkshareStockProvider
from app.providers.base import StockDataProvider

_memory_cache = InMemoryCacheRepository()


def get_stock_provider() -> StockDataProvider:
    try:
        return AkshareStockProvider()
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=503, detail="Stock provider unavailable") from exc


def get_llm() -> BaseChatModel:
    return init_chat_model(model="deepseek-chat")


def get_cache() -> CacheRepository:
    if settings.cache_backend == "redis":
        return RedisCacheRepository(Redis.from_url(settings.redis_url))
    return _memory_cache
```

```python
# apps/api/app/jobs/prewarm_hot_symbols.py
from app.api.deps import get_stock_provider


def build_hot_symbols(seed_symbols: list[str], recent_symbols: list[str]) -> list[str]:
    ordered: list[str] = []
    for symbol in [*seed_symbols, *recent_symbols]:
        if symbol not in ordered:
            ordered.append(symbol)
    return ordered


def prewarm_symbols(symbols: list[str], intervals: list[str] | None = None) -> None:
    provider = get_stock_provider()
    intervals = intervals or ["1d", "15m", "30m", "60m"]
    for symbol in symbols:
        provider.get_quote(symbol)
        for interval in intervals:
            provider.get_candles(symbol, interval)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd apps/api && python -m pytest tests/test_cache_repository.py tests/test_prewarm_hot_symbols.py -q`

Expected: PASS

- [ ] **Step 5: Commit the cache slice**

```bash
git add apps/api/app/core/cache.py apps/api/app/api/deps.py apps/api/app/jobs/prewarm_hot_symbols.py apps/api/tests/test_cache_repository.py apps/api/tests/test_prewarm_hot_symbols.py
git commit -m "feat: add cache repository and prewarm job"
```

## Task 8: Add typed frontend data access, search page, and recent history

**Files:**
- Create: `apps/web/lib/types.ts`
- Create: `apps/web/lib/api.ts`
- Create: `apps/web/lib/storage.ts`
- Create: `apps/web/lib/query-client.ts`
- Create: `apps/web/components/providers.tsx`
- Create: `apps/web/components/search-box.tsx`
- Create: `apps/web/components/recent-history.tsx`
- Modify: `apps/web/app/layout.tsx`
- Modify: `apps/web/app/page.tsx`
- Test: `apps/web/tests/search-box.test.tsx`

- [ ] **Step 1: Write the failing homepage search test**

```tsx
// apps/web/tests/search-box.test.tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import { SearchBox } from "../components/search-box";

describe("SearchBox", () => {
  it("renders search results from the API", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" }],
    }) as unknown as typeof fetch;

    render(
      <QueryClientProvider client={new QueryClient()}>
        <SearchBox />
      </QueryClientProvider>,
    );

    fireEvent.change(screen.getByPlaceholderText("输入股票代码或简称"), {
      target: { value: "平安" },
    });

    await waitFor(() => {
      expect(screen.getByText("平安银行")).toBeInTheDocument();
    });
  });
});
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd apps/web && npm run test -- tests/search-box.test.tsx`

Expected: FAIL because the query provider, typed API client, and SearchBox do not exist

- [ ] **Step 3: Implement the frontend API layer, storage helpers, and homepage components**

```ts
// apps/web/lib/types.ts
export type StockIdentity = {
  symbol: string;
  name: string;
  market: string;
  exchange: string;
};

export type QuoteSnapshot = {
  symbol: string;
  price: number;
  changePercent: number;
  turnoverRate: number;
  marketCap: number;
  timestamp: string;
};

export type Candle = {
  symbol: string;
  interval: "1d" | "15m" | "30m" | "60m";
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  amount: number;
  timestamp: string;
};

export type IndicatorPoint = {
  timestamp: string;
  ma5: number | null;
  ma10: number | null;
  ma20: number | null;
  macd: number | null;
  signal: number | null;
  histogram: number | null;
  rsi14: number | null;
};

export type IndicatorResponse = {
  symbol: string;
  interval: Candle["interval"];
  points: IndicatorPoint[];
};

export type NewsItem = {
  symbol: string;
  title: string;
  summary: string;
  publishedAt: string;
  source: string;
  url: string;
};

export type AnalysisResponse = {
  stock: StockIdentity;
  interval: Candle["interval"];
  summary: string;
  evidence: string[];
  disclaimer: string;
  generatedAt: string;
};
```

```ts
// apps/web/lib/api.ts
import type { AnalysisResponse, Candle, IndicatorResponse, NewsItem, QuoteSnapshot, StockIdentity } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function searchStocks(query: string): Promise<StockIdentity[]> {
  return fetchJson(`/stocks/search?q=${encodeURIComponent(query)}`);
}

export function getQuote(symbol: string): Promise<QuoteSnapshot> {
  return fetchJson(`/stocks/${symbol}/quote`);
}

export function getCandles(symbol: string, interval: Candle["interval"]): Promise<Candle[]> {
  return fetchJson(`/stocks/${symbol}/candles?interval=${interval}`);
}

export function getIndicators(symbol: string, interval: Candle["interval"]): Promise<IndicatorResponse> {
  return fetchJson(`/stocks/${symbol}/indicators?interval=${interval}`);
}

export function getNews(symbol: string): Promise<NewsItem[]> {
  return fetchJson(`/stocks/${symbol}/news`);
}

export function getAnalysis(symbol: string, interval: Candle["interval"]): Promise<AnalysisResponse> {
  return fetchJson(`/stocks/${symbol}/analysis?interval=${interval}`);
}

export function followUp(symbol: string, interval: Candle["interval"], question: string): Promise<AnalysisResponse> {
  return fetchJson(`/stocks/${symbol}/analysis/follow-up`, {
    method: "POST",
    body: JSON.stringify({ interval, question }),
  });
}
```

```ts
// apps/web/lib/storage.ts
import type { StockIdentity } from "./types";

const HISTORY_KEY = "stockapp:history:v1";
const FAVORITES_KEY = "stockapp:favorites:v1";

type StoredCollection = {
  schemaVersion: 1;
  items: Array<StockIdentity & { updatedAt: string }>;
};

function readCollection(key: string): StoredCollection {
  if (typeof window === "undefined") {
    return { schemaVersion: 1, items: [] };
  }
  const raw = window.localStorage.getItem(key);
  if (!raw) {
    return { schemaVersion: 1, items: [] };
  }
  return JSON.parse(raw) as StoredCollection;
}

function writeCollection(key: string, value: StoredCollection): void {
  window.localStorage.setItem(key, JSON.stringify(value));
}

export function listHistory(): StoredCollection["items"] {
  return readCollection(HISTORY_KEY).items;
}

export function pushHistory(stock: StockIdentity): void {
  const current = readCollection(HISTORY_KEY).items.filter((item) => item.symbol !== stock.symbol);
  const next = [{ ...stock, updatedAt: new Date().toISOString() }, ...current].slice(0, 20);
  writeCollection(HISTORY_KEY, { schemaVersion: 1, items: next });
}

export function listFavorites(): StoredCollection["items"] {
  return readCollection(FAVORITES_KEY).items;
}

export function toggleFavorite(stock: StockIdentity): void {
  const current = readCollection(FAVORITES_KEY).items;
  const exists = current.some((item) => item.symbol === stock.symbol);
  const next = exists
    ? current.filter((item) => item.symbol !== stock.symbol)
    : [{ ...stock, updatedAt: new Date().toISOString() }, ...current];
  writeCollection(FAVORITES_KEY, { schemaVersion: 1, items: next });
}
```

```ts
// apps/web/lib/query-client.ts
import { QueryClient } from "@tanstack/react-query";

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}
```

```tsx
// apps/web/components/providers.tsx
"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { createQueryClient } from "@/lib/query-client";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(createQueryClient);
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
```

```tsx
// apps/web/components/search-box.tsx
"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { searchStocks } from "@/lib/api";

export function SearchBox() {
  const [query, setQuery] = useState("");
  const result = useQuery({
    queryKey: ["stocks", "search", query],
    queryFn: () => searchStocks(query),
    enabled: query.trim().length > 0,
  });

  return (
    <section>
      <input
        placeholder="输入股票代码或简称"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      {result.data ? (
        <ul>
          {result.data.map((stock) => (
            <li key={stock.symbol}>
              <Link href={`/stock/${stock.symbol}`}>
                {stock.name} ({stock.symbol})
              </Link>
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
```

```tsx
// apps/web/components/recent-history.tsx
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { listHistory } from "@/lib/storage";

export function RecentHistory() {
  const [items, setItems] = useState(listHistory());

  useEffect(() => {
    setItems(listHistory());
  }, []);

  return (
    <section>
      <h2>最近浏览</h2>
      <ul>
        {items.map((item) => (
          <li key={item.symbol}>
            <Link href={`/stock/${item.symbol}`}>
              {item.name} ({item.symbol})
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
```

```tsx
// apps/web/app/layout.tsx
import type { Metadata } from "next";
import "./globals.css";

import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "A 股行情查询",
  description: "A 股股票查询、K 线、指标与 AI 走势说明",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

```tsx
// apps/web/app/page.tsx
import { RecentHistory } from "@/components/recent-history";
import { SearchBox } from "@/components/search-box";

export default function HomePage() {
  return (
    <main style={{ margin: "0 auto", maxWidth: 960, padding: "48px 24px" }}>
      <h1>A 股行情查询</h1>
      <p>搜索股票代码或简称，查看 K 线、指标与走势说明。</p>
      <SearchBox />
      <RecentHistory />
    </main>
  );
}
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `cd apps/web && npm run test -- tests/search-box.test.tsx`

Expected: PASS

- [ ] **Step 5: Commit the homepage data-access slice**

```bash
git add apps/web/app/layout.tsx apps/web/app/page.tsx apps/web/components/providers.tsx apps/web/components/search-box.tsx apps/web/components/recent-history.tsx apps/web/lib/api.ts apps/web/lib/types.ts apps/web/lib/storage.ts apps/web/lib/query-client.ts apps/web/tests/search-box.test.tsx
git commit -m "feat: add homepage search and recent history"
```

## Task 9: Build the stock detail page with chart, indicators, and analysis

**Files:**
- Create: `apps/web/components/stock-header.tsx`
- Create: `apps/web/components/candles-chart.tsx`
- Create: `apps/web/components/indicator-panel.tsx`
- Create: `apps/web/components/analysis-card.tsx`
- Create: `apps/web/components/follow-up-chat.tsx`
- Create: `apps/web/components/stock-detail-scene.tsx`
- Create: `apps/web/app/stock/[symbol]/page.tsx`
- Modify: `apps/web/package.json`
- Test: `apps/web/tests/stock-detail-scene.test.tsx`

- [ ] **Step 1: Install the chart dependency**

Run: `cd apps/web && npm install echarts echarts-for-react @tanstack/react-query`

Expected: chart and query packages are added to `apps/web/package.json`

- [ ] **Step 2: Write the failing stock detail test**

```tsx
// apps/web/tests/stock-detail-scene.test.tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";

import { StockDetailScene } from "../components/stock-detail-scene";

describe("StockDetailScene", () => {
  it("renders quote data, interval tabs, and analysis text", async () => {
    global.fetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          symbol: "000001",
          price: 12.34,
          changePercent: 1.9,
          turnoverRate: 2.4,
          marketCap: 12345678900,
          timestamp: "2026-04-06T15:00:00",
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          {
            symbol: "000001",
            interval: "1d",
            open: 12,
            high: 12.5,
            low: 11.8,
            close: 12.34,
            volume: 123456,
            amount: 654321,
            timestamp: "2026-04-06T15:00:00",
          },
        ],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          symbol: "000001",
          interval: "1d",
          points: [
            {
              timestamp: "2026-04-06T15:00:00",
              ma5: 12.1,
              ma10: 11.9,
              ma20: 11.5,
              macd: 0.2,
              signal: 0.15,
              histogram: 0.05,
              rsi14: 61,
            },
          ],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          stock: { symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" },
          interval: "1d",
          summary: "最近走势偏强，量价配合改善。",
          evidence: ["最新价: 12.34"],
          disclaimer: "仅用于辅助理解，不构成投资建议。",
          generatedAt: "2026-04-06T15:01:00",
        }),
      }) as unknown as typeof fetch;

    render(
      <QueryClientProvider client={new QueryClient()}>
        <StockDetailScene symbol="000001" />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("最近走势偏强，量价配合改善。")).toBeInTheDocument();
    });

    expect(screen.getByRole("button", { name: "日 K" })).toBeInTheDocument();
    expect(screen.getByText("12.34")).toBeInTheDocument();
  });
});
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `cd apps/web && npm run test -- tests/stock-detail-scene.test.tsx`

Expected: FAIL because the stock detail scene and its child components do not exist

- [ ] **Step 4: Implement the stock detail scene**

```tsx
// apps/web/components/stock-header.tsx
"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import { listFavorites, toggleFavorite } from "@/lib/storage";
import type { QuoteSnapshot, StockIdentity } from "@/lib/types";

export function StockHeader({ stock, quote }: { stock: StockIdentity; quote: QuoteSnapshot }) {
  const [refreshKey, setRefreshKey] = useState(0);
  const isFavorite = useMemo(
    () => listFavorites().some((item) => item.symbol === stock.symbol),
    [stock.symbol, refreshKey],
  );

  return (
    <section>
      <nav>
        <Link href="/">首页</Link>
        {" / "}
        <Link href="/watchlist">自选股</Link>
      </nav>
      <h1>
        {stock.name} ({stock.symbol})
      </h1>
      <p>{quote.price}</p>
      <p>涨跌幅: {quote.changePercent}%</p>
      <p>换手率: {quote.turnoverRate}%</p>
      <button
        onClick={() => {
          toggleFavorite(stock);
          setRefreshKey((value) => value + 1);
        }}
      >
        {isFavorite ? "移除自选" : "加入自选"}
      </button>
    </section>
  );
}
```

```tsx
// apps/web/components/candles-chart.tsx
"use client";

import ReactECharts from "echarts-for-react";

import type { Candle, IndicatorResponse } from "@/lib/types";

export function CandlesChart({
  candles,
  indicators,
}: {
  candles: Candle[];
  indicators: IndicatorResponse;
}) {
  const option = {
    tooltip: { trigger: "axis" },
    axisPointer: { link: [{ xAxisIndex: "all" }] },
    xAxis: [
      { type: "category", data: candles.map((item) => item.timestamp) },
      { type: "category", gridIndex: 1, data: candles.map((item) => item.timestamp) },
    ],
    yAxis: [{ scale: true }, { gridIndex: 1, scale: true }],
    grid: [{ left: 32, right: 16, top: 24, height: 280 }, { left: 32, right: 16, top: 328, height: 100 }],
    series: [
      {
        type: "candlestick",
        data: candles.map((item) => [item.open, item.close, item.low, item.high]),
      },
      {
        type: "line",
        data: indicators.points.map((item) => item.ma5),
        smooth: true,
        showSymbol: false,
      },
      {
        type: "line",
        data: indicators.points.map((item) => item.ma10),
        smooth: true,
        showSymbol: false,
      },
      {
        type: "line",
        data: indicators.points.map((item) => item.ma20),
        smooth: true,
        showSymbol: false,
      },
      {
        xAxisIndex: 1,
        yAxisIndex: 1,
        type: "bar",
        data: candles.map((item) => item.volume),
      },
    ],
  };

  return <ReactECharts option={option} style={{ height: 460 }} />;
}
```

```tsx
// apps/web/components/indicator-panel.tsx
"use client";

import { useState } from "react";

import type { IndicatorResponse } from "@/lib/types";

export function IndicatorPanel({ indicators }: { indicators: IndicatorResponse }) {
  const [mode, setMode] = useState<"macd" | "rsi">("macd");

  return (
    <section>
      <div>
        <button onClick={() => setMode("macd")}>MACD</button>
        <button onClick={() => setMode("rsi")}>RSI</button>
      </div>
      <pre>
        {mode === "macd"
          ? JSON.stringify(
              indicators.points.map((item) => ({
                timestamp: item.timestamp,
                macd: item.macd,
                signal: item.signal,
                histogram: item.histogram,
              })),
              null,
              2,
            )
          : JSON.stringify(
              indicators.points.map((item) => ({
                timestamp: item.timestamp,
                rsi14: item.rsi14,
              })),
              null,
              2,
            )}
      </pre>
    </section>
  );
}
```

```tsx
// apps/web/components/analysis-card.tsx
import type { AnalysisResponse } from "@/lib/types";

export function AnalysisCard({ analysis }: { analysis: AnalysisResponse }) {
  return (
    <section>
      <h2>近期走势说明</h2>
      <p>{analysis.summary}</p>
      <ul>
        {analysis.evidence.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <small>{analysis.disclaimer}</small>
    </section>
  );
}
```

```tsx
// apps/web/components/follow-up-chat.tsx
"use client";

import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { followUp } from "@/lib/api";
import type { AnalysisResponse, Candle } from "@/lib/types";

export function FollowUpChat({
  symbol,
  interval,
}: {
  symbol: string;
  interval: Candle["interval"];
}) {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<AnalysisResponse[]>([]);
  const mutation = useMutation({
    mutationFn: (nextQuestion: string) => followUp(symbol, interval, nextQuestion),
    onSuccess: (response) => {
      setHistory((current) => [...current, response]);
      setQuestion("");
    },
  });

  return (
    <section>
      <h2>继续追问</h2>
      <input value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="例如：最近为什么跌？" />
      <button onClick={() => mutation.mutate(question)} disabled={!question.trim()}>
        发送
      </button>
      {history.map((item) => (
        <article key={`${item.generatedAt}-${item.summary}`}>
          <p>{item.summary}</p>
        </article>
      ))}
    </section>
  );
}
```

```tsx
// apps/web/components/stock-detail-scene.tsx
"use client";

import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";

import { AnalysisCard } from "@/components/analysis-card";
import { CandlesChart } from "@/components/candles-chart";
import { FollowUpChat } from "@/components/follow-up-chat";
import { IndicatorPanel } from "@/components/indicator-panel";
import { StockHeader } from "@/components/stock-header";
import { getAnalysis, getCandles, getIndicators, getNews, getQuote } from "@/lib/api";
import { pushHistory } from "@/lib/storage";
import type { Candle } from "@/lib/types";

const STOCK_NAME_MAP: Record<string, { name: string; market: string; exchange: string }> = {
  "000001": { name: "平安银行", market: "A股", exchange: "SZ" },
};

export function StockDetailScene({ symbol }: { symbol: string }) {
  const [interval, setInterval] = useState<Candle["interval"]>("1d");
  const stock = useMemo(
    () => ({ symbol, ...(STOCK_NAME_MAP[symbol] ?? { name: symbol, market: "A股", exchange: "SZ" }) }),
    [symbol],
  );

  const quote = useQuery({ queryKey: ["stock", symbol, "quote"], queryFn: () => getQuote(symbol) });
  const candles = useQuery({ queryKey: ["stock", symbol, "candles", interval], queryFn: () => getCandles(symbol, interval) });
  const indicators = useQuery({ queryKey: ["stock", symbol, "indicators", interval], queryFn: () => getIndicators(symbol, interval) });
  const news = useQuery({ queryKey: ["stock", symbol, "news"], queryFn: () => getNews(symbol) });
  const analysis = useQuery({ queryKey: ["stock", symbol, "analysis", interval], queryFn: () => getAnalysis(symbol, interval) });

  useEffect(() => {
    pushHistory(stock);
  }, [stock]);

  if (quote.isPending || candles.isPending || indicators.isPending) {
    return <p>加载中...</p>;
  }

  if (quote.isError || candles.isError || indicators.isError) {
    return <p>数据加载失败，请稍后重试。</p>;
  }

  return (
    <main style={{ margin: "0 auto", maxWidth: 1200, padding: "32px 24px" }}>
      <StockHeader stock={stock} quote={quote.data} />
      <div>
        {(["1d", "15m", "30m", "60m"] as const).map((item) => (
          <button key={item} onClick={() => setInterval(item)}>
            {item === "1d" ? "日 K" : item}
          </button>
        ))}
      </div>
      <CandlesChart candles={candles.data} indicators={indicators.data} />
      <IndicatorPanel indicators={indicators.data} />
      {analysis.data ? <AnalysisCard analysis={analysis.data} /> : <p>走势说明加载中...</p>}
      <p>相关新闻数量：{news.data?.length ?? 0}</p>
      <FollowUpChat symbol={symbol} interval={interval} />
    </main>
  );
}
```

```tsx
// apps/web/app/stock/[symbol]/page.tsx
import { StockDetailScene } from "@/components/stock-detail-scene";

export default async function StockDetailPage({
  params,
}: {
  params: Promise<{ symbol: string }>;
}) {
  const { symbol } = await params;
  return <StockDetailScene symbol={symbol} />;
}
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `cd apps/web && npm run test -- tests/stock-detail-scene.test.tsx`

Expected: PASS

- [ ] **Step 6: Commit the stock detail slice**

```bash
git add apps/web/app/stock/[symbol]/page.tsx apps/web/components/stock-header.tsx apps/web/components/candles-chart.tsx apps/web/components/indicator-panel.tsx apps/web/components/analysis-card.tsx apps/web/components/follow-up-chat.tsx apps/web/components/stock-detail-scene.tsx apps/web/tests/stock-detail-scene.test.tsx apps/web/package.json apps/web/package-lock.json
git commit -m "feat: add stock detail page with charts and analysis"
```

## Task 10: Add the watchlist page and local watchlist UX

**Files:**
- Create: `apps/web/components/watchlist-table.tsx`
- Create: `apps/web/app/watchlist/page.tsx`
- Modify: `apps/web/components/stock-header.tsx`
- Test: `apps/web/tests/watchlist-page.test.tsx`

- [ ] **Step 1: Write the failing watchlist test**

```tsx
// apps/web/tests/watchlist-page.test.tsx
import { render, screen } from "@testing-library/react";

import WatchlistPage from "../app/watchlist/page";

describe("WatchlistPage", () => {
  it("renders the watchlist heading", () => {
    render(<WatchlistPage />);

    expect(screen.getByRole("heading", { name: "自选股" })).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd apps/web && npm run test -- tests/watchlist-page.test.tsx`

Expected: FAIL because the watchlist page does not exist

- [ ] **Step 3: Implement the watchlist page**

```tsx
// apps/web/components/watchlist-table.tsx
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { listFavorites, toggleFavorite } from "@/lib/storage";

export function WatchlistTable() {
  const [items, setItems] = useState(listFavorites());

  useEffect(() => {
    setItems(listFavorites());
  }, []);

  return (
    <table>
      <thead>
        <tr>
          <th>股票</th>
          <th>代码</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        {items.map((item) => (
          <tr key={item.symbol}>
            <td>{item.name}</td>
            <td>
              <Link href={`/stock/${item.symbol}`}>{item.symbol}</Link>
            </td>
            <td>
              <button
                onClick={() => {
                  toggleFavorite(item);
                  setItems(listFavorites());
                }}
              >
                移除
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

```tsx
// apps/web/app/watchlist/page.tsx
import { WatchlistTable } from "@/components/watchlist-table";

export default function WatchlistPage() {
  return (
    <main style={{ margin: "0 auto", maxWidth: 960, padding: "48px 24px" }}>
      <h1>自选股</h1>
      <WatchlistTable />
    </main>
  );
}
```

```tsx
// apps/web/components/stock-header.tsx
"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import { listFavorites, toggleFavorite } from "@/lib/storage";
import type { QuoteSnapshot, StockIdentity } from "@/lib/types";

export function StockHeader({ stock, quote }: { stock: StockIdentity; quote: QuoteSnapshot }) {
  const [refreshKey, setRefreshKey] = useState(0);
  const isFavorite = useMemo(
    () => listFavorites().some((item) => item.symbol === stock.symbol),
    [stock.symbol, refreshKey],
  );

  return (
    <section>
      <nav>
        <Link href="/">首页</Link>
        {" / "}
        <Link href="/watchlist">自选股</Link>
      </nav>
      <h1>
        {stock.name} ({stock.symbol})
      </h1>
      <p>{quote.price}</p>
      <p>涨跌幅: {quote.changePercent}%</p>
      <p>换手率: {quote.turnoverRate}%</p>
      <button
        onClick={() => {
          toggleFavorite(stock);
          setRefreshKey((value) => value + 1);
        }}
      >
        {isFavorite ? "移除自选" : "加入自选"}
      </button>
    </section>
  );
}
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `cd apps/web && npm run test -- tests/watchlist-page.test.tsx`

Expected: PASS

- [ ] **Step 5: Commit the watchlist slice**

```bash
git add apps/web/app/watchlist/page.tsx apps/web/components/watchlist-table.tsx apps/web/components/stock-header.tsx apps/web/tests/watchlist-page.test.tsx
git commit -m "feat: add watchlist page"
```

## Task 11: Final verification and acceptance pass

**Files:**
- Modify: `apps/web/components/analysis-card.tsx`
- Create: `apps/api/tests/test_end_to_end_contract.py`
- Test: `apps/api/tests/test_stock_analysis_api.py`
- Test: `apps/web/tests/stock-detail-scene.test.tsx`

- [ ] **Step 1: Write the final acceptance contract test**

```python
# apps/api/tests/test_end_to_end_contract.py
from fastapi.testclient import TestClient

from app.main import app


def test_health_route_still_exists() -> None:
    client = TestClient(app)
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run the focused backend test suite**

Run: `cd apps/api && python -m pytest tests/test_health.py tests/test_stock_search_api.py tests/test_stock_quote_api.py tests/test_stock_candles_api.py tests/test_indicator_service.py tests/test_stock_news_api.py tests/test_analysis_service.py tests/test_stock_analysis_api.py tests/test_cache_repository.py tests/test_prewarm_hot_symbols.py tests/test_end_to_end_contract.py -q`

Expected: PASS

- [ ] **Step 3: Add the visible disclaimer to the analysis card**

```tsx
// apps/web/components/analysis-card.tsx
import type { AnalysisResponse } from "@/lib/types";

export function AnalysisCard({ analysis }: { analysis: AnalysisResponse }) {
  return (
    <section>
      <h2>近期走势说明</h2>
      <p>{analysis.summary}</p>
      <ul>
        {analysis.evidence.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <small>{analysis.disclaimer}</small>
      <p>以下内容基于公开市场数据、技术指标和近期信息生成，仅用于辅助理解，不构成投资建议。</p>
    </section>
  );
}
```

- [ ] **Step 4: Run the focused frontend test suite**

Run: `cd apps/web && npm run test -- tests/home-page.test.tsx tests/search-box.test.tsx tests/stock-detail-scene.test.tsx tests/watchlist-page.test.tsx`

Expected: PASS

- [ ] **Step 5: Run both apps locally for a manual smoke test**

Run: `cd apps/api && uvicorn app.main:app --reload`

Expected: FastAPI starts on `http://127.0.0.1:8000`

Run in a second terminal: `cd apps/web && npm run dev`

Expected: Next.js starts on `http://localhost:3000`

Manual checks:

- Search for `平安银行`
- Open the detail page
- Switch `日 K / 15m / 30m / 60m`
- Confirm `MACD / RSI` toggle works
- Confirm the analysis disclaimer is visible
- Add and remove the stock from the watchlist

- [ ] **Step 6: Commit the acceptance pass**

```bash
git add apps/api/tests/test_end_to_end_contract.py apps/web/components/analysis-card.tsx
git commit -m "test: add MVP acceptance coverage"
```

## Self-Review Checklist

### Spec Coverage

- Search page: covered in Task 8
- Stock detail page: covered in Task 9
- Watchlist and recent history: covered in Task 8 and Task 10
- Multi-interval K-line and indicators: covered in Task 4 and Task 9
- News retrieval: covered in Task 5
- LangGraph default analysis and follow-up: covered in Task 6 and Task 9
- Cache and prewarm: covered in Task 7
- Disclaimer and degraded UX: covered in Task 9 and Task 11

### Placeholder Scan

- No placeholder markers remain anywhere in the plan
- Every code-changing step includes code
- Every test-running step includes exact commands and expected outcomes

### Type Consistency

- Frontend interval values are `1d | 15m | 30m | 60m`
- Backend route validation uses the same interval values
- Indicator payloads use `IndicatorResponse` plus `IndicatorPoint[]` end-to-end
- Analysis payloads use `AnalysisRequest`, `AnalysisResponse`, and `FollowUpRequest` consistently
