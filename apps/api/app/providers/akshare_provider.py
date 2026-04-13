from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from importlib import import_module
from typing import Any, Callable

from app.domain.models import Candle, NewsItem, QuoteSnapshot, StockIdentity
from app.providers.base import DailyRange, StockDataProvider


class AkshareStockProvider(StockDataProvider):
    def __init__(self, now: Callable[[], datetime] | None = None) -> None:
        self._ensure_no_proxy()
        self._ak = import_module("akshare")
        self._requests = import_module("requests")
        self._now = now or datetime.now
        self._stock_identities: list[StockIdentity] | None = None

    def search_stocks(self, query: str) -> list[StockIdentity]:
        keyword = query.strip().lower()
        stocks = self._load_stock_identities()
        if not keyword:
            return stocks[:20]
        return [
            stock
            for stock in stocks
            if keyword in stock.symbol.lower() or keyword in stock.name.lower()
        ][:20]

    def get_quote(self, symbol: str) -> QuoteSnapshot:
        selected = self._get_quote_row(symbol)
        if "现价" in selected or "涨跌" in selected:
            current_price = self._num(selected, "现价")
            change = self._num(selected, "涨跌")
            change_percent = self._num(selected, "涨幅")
            turnover = self._num(selected, "成交额")
            turnover_rate = self._num(selected, "周转率")
            market_cap = self._num(selected, "流通值", "资产净值/总市值")
            timestamp = self._parse_dt(selected.get("时间"))
        else:
            previous_close = self._num(selected, "previous_close")
            current_price = self._num(selected, "price")
            change = current_price - previous_close
            change_percent = 0.0 if previous_close == 0 else change / previous_close * 100
            turnover = self._num(selected, "amount")
            turnover_rate = 0.0
            market_cap = 0.0
            timestamp = self._now()
        return QuoteSnapshot(
            symbol=symbol,
            price=current_price,
            change=round(change, 4),
            changePercent=round(change_percent, 4),
            turnover=turnover,
            turnoverRate=round(turnover_rate, 4),
            marketCap=round(market_cap, 2),
            timestamp=timestamp,
        )

    def get_candles(self, symbol: str, interval: str, daily_range: DailyRange = "1y") -> list[Candle]:
        if interval == "1d":
            rows = self._load_daily_rows(symbol, daily_range)
            candles = [self._build_candle(symbol, interval, row, "date", "日期", "day") for row in rows]
            return self._filter_daily_candles(candles, daily_range)

        minute_map = {"15m": "15", "30m": "30", "60m": "60"}
        period = minute_map.get(interval)
        if period is None:
            raise ValueError(f"unsupported interval: {interval}")
        frame = self._ak.stock_zh_a_minute(symbol=self._tx_symbol(symbol), period=period, adjust="qfq")
        rows = self._records(frame)
        return [self._build_candle(symbol, interval, row, "day", "时间", "日期") for row in rows]

    def get_recent_news(self, symbol: str) -> list[NewsItem]:
        try:
            frame = self._ak.stock_news_em(symbol=symbol)
            rows = self._records(frame)
        except Exception:
            return []
        items = [
            NewsItem(
                symbol=symbol,
                title=str(row.get("新闻标题") or row.get("标题") or "").strip(),
                summary=str(row.get("新闻内容") or row.get("内容") or "").strip(),
                publishedAt=self._parse_dt(row.get("发布时间") or row.get("时间")),
                source=str(row.get("文章来源") or row.get("来源") or "").strip(),
                url=str(row.get("新闻链接") or row.get("链接") or "").strip(),
            )
            for row in rows
        ]
        return sorted(items, key=lambda item: item.published_at, reverse=True)

    def _load_stock_identities(self) -> list[StockIdentity]:
        if self._stock_identities is not None:
            return self._stock_identities

        identities: list[StockIdentity] = []

        try:
            sz_rows = self._records(self._ak.stock_info_sz_name_code())
            for row in sz_rows:
                symbol = str(row.get("A股代码") or row.get("code") or "").strip()
                name = str(row.get("A股简称") or row.get("name") or "").strip()
                if symbol and name:
                    identities.append(StockIdentity(symbol=symbol, name=name, market="A股", exchange="SZ"))
        except Exception:
            pass

        try:
            sh_rows = self._records(self._ak.stock_info_sh_name_code(symbol="主板A股"))
            for row in sh_rows:
                symbol = str(row.get("证券代码") or row.get("code") or "").strip()
                name = str(row.get("证券简称") or row.get("name") or "").strip()
                if symbol and name:
                    identities.append(StockIdentity(symbol=symbol, name=name, market="A股", exchange="SH"))
        except Exception:
            pass

        if not identities:
            raise RuntimeError("unable to load stock identities from AkShare")

        unique: dict[str, StockIdentity] = {}
        for stock in identities:
            unique[stock.symbol] = stock
        self._stock_identities = list(unique.values())
        return self._stock_identities

    def _build_candle(self, symbol: str, interval: str, row: dict[str, Any], *time_keys: str) -> Candle:
        ts_value = None
        for key in time_keys:
            if key in row:
                ts_value = row.get(key)
                break
        ts_value = ts_value or row.get("日期") or row.get("时间") or row.get("date") or row.get("day")
        return Candle(
            symbol=symbol,
            interval=interval,
            open=self._num(row, "开盘", "open"),
            high=self._num(row, "最高", "high"),
            low=self._num(row, "最低", "low"),
            close=self._num(row, "收盘", "close"),
            volume=self._num(row, "成交量", "volume"),
            amount=self._num(row, "成交额", "amount"),
            timestamp=self._parse_dt(ts_value),
        )

    def _load_daily_rows(self, symbol: str, daily_range: DailyRange) -> list[dict[str, Any]]:
        if daily_range == "all":
            frame = self._ak.stock_zh_a_hist_tx(symbol=self._tx_symbol(symbol))
            return self._records(frame)

        end_date = self._now().date()
        start_date = end_date - timedelta(days=365 if daily_range == "1y" else 365 * 3)

        bounded_candidates = [
            ("stock_zh_a_hist", {"symbol": symbol, "period": "daily", "start_date": start_date.strftime("%Y%m%d"), "end_date": end_date.strftime("%Y%m%d"), "adjust": "qfq"}),
            ("stock_zh_a_hist_tx", {"symbol": self._tx_symbol(symbol), "start_date": start_date.strftime("%Y-%m-%d"), "end_date": end_date.strftime("%Y-%m-%d")}),
        ]

        for func_name, kwargs in bounded_candidates:
            func = getattr(self._ak, func_name, None)
            if not callable(func):
                continue
            try:
                return self._records(func(**kwargs))
            except Exception:
                continue

        frame = self._ak.stock_zh_a_hist_tx(symbol=self._tx_symbol(symbol))
        return self._records(frame)

    def _filter_daily_candles(self, candles: list[Candle], daily_range: DailyRange) -> list[Candle]:
        if daily_range == "all" or not candles:
            return candles

        latest_ts = candles[-1].timestamp
        cutoff = latest_ts - timedelta(days=365 if daily_range == "1y" else 365 * 3)
        return [candle for candle in candles if candle.timestamp >= cutoff]

    def _records(self, payload: Any) -> list[dict[str, Any]]:
        if payload is None:
            return []
        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]
        to_dict = getattr(payload, "to_dict", None)
        if callable(to_dict):
            try:
                return list(to_dict("records"))
            except TypeError:
                pass
        return []

    def _get_sina_quote(self, symbol: str) -> dict[str, Any]:
        prefixed = self._tx_symbol(symbol)
        response = self._requests.get(
            f"http://hq.sinajs.cn/list={prefixed}",
            headers={
                "Referer": "https://finance.sina.com.cn/",
                "User-Agent": "Mozilla/5.0",
            },
            timeout=20,
        )
        response.encoding = "gbk"
        match = re.search(r'="([^"]+)"', response.text)
        if not match:
            raise ValueError(f"quote payload unavailable for {symbol}")
        parts = match.group(1).split(",")
        if len(parts) < 10:
            raise ValueError(f"quote payload malformed for {symbol}")
        return {
            "name": parts[0],
            "open": float(parts[1]),
            "previous_close": float(parts[2]),
            "price": float(parts[3]),
            "high": float(parts[4]),
            "low": float(parts[5]),
            "volume": float(parts[8]),
            "amount": float(parts[9]),
        }

    def _get_quote_row(self, symbol: str) -> dict[str, Any]:
        xq_symbol = f"{self._exchange(symbol)}{symbol}"
        try:
            payload = self._records(self._ak.stock_individual_spot_xq(symbol=xq_symbol))
            mapped = self._kv_rows_to_map(payload)
            if mapped:
                return mapped
        except Exception:
            pass
        return self._get_sina_quote(symbol)

    def _kv_rows_to_map(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        mapped: dict[str, Any] = {}
        for row in rows:
            item = row.get("item")
            if not isinstance(item, str):
                continue
            mapped[item] = row.get("value")
        return mapped

    def _num(self, row: dict[str, Any], *keys: str) -> float:
        raw: Any = 0
        for key in keys:
            if key in row:
                raw = row.get(key)
                break
        if raw is None:
            return 0.0
        if isinstance(raw, str):
            raw = raw.replace(",", "").strip() or "0"
        return float(raw)

    def _parse_dt(self, value: Any) -> datetime:
        if isinstance(value, datetime):
            return value
        text = str(value or "").strip().replace("/", "-")
        if not text:
            return self._now()
        if len(text) == 10:
            text = f"{text} 00:00:00"
        return datetime.fromisoformat(text)

    def _exchange(self, symbol: str) -> str:
        if symbol.startswith(("5", "6", "9")):
            return "SH"
        return "SZ"

    def _tx_symbol(self, symbol: str) -> str:
        return f"{self._exchange(symbol).lower()}{symbol}"

    def _ensure_no_proxy(self) -> None:
        # Some hosts inject a system proxy that breaks AKShare endpoints.
        if os.environ.get("NO_PROXY") or os.environ.get("no_proxy"):
            return
        os.environ["NO_PROXY"] = "*"
        os.environ["no_proxy"] = "*"
