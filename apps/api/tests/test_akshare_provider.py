from __future__ import annotations

import sys
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

from app.providers.akshare_provider import AkshareStockProvider


def test_search_stocks_filters_and_maps_identity(monkeypatch) -> None:
    calls: dict[str, str] = {}

    def fake_sh(symbol: str):
        calls["sh_symbol"] = symbol
        return [{"证券代码": "600519", "证券简称": "贵州茅台"}]

    fake_ak = SimpleNamespace(
        stock_info_sz_name_code=lambda: [{"A股代码": "000001", "A股简称": "平安银行"}],
        stock_info_sh_name_code=fake_sh,
    )
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    provider = AkshareStockProvider()
    result = provider.search_stocks("平安")

    assert len(result) == 1
    assert result[0].symbol == "000001"
    assert result[0].name == "平安银行"
    assert result[0].market == "A股"
    assert result[0].exchange == "SZ"
    assert calls["sh_symbol"] == "主板A股"


def test_get_quote_maps_snapshot_fields(monkeypatch) -> None:
    fake_ak = SimpleNamespace(
        stock_individual_spot_xq=lambda symbol: [
            {"item": "代码", "value": symbol},
            {"item": "现价", "value": 1688.0},
            {"item": "涨跌", "value": 12.5},
            {"item": "涨幅", "value": 0.74},
            {"item": "成交额", "value": 4560000000.0},
            {"item": "周转率", "value": 1.2},
            {"item": "流通值", "value": 2120000000000.0},
            {"item": "时间", "value": "2026-04-06 15:00:00"},
        ]
    )
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    provider = AkshareStockProvider(now=lambda: datetime(2026, 4, 6, 15, 0, 0))
    quote = provider.get_quote("600519")

    assert quote.symbol == "600519"
    assert quote.price == 1688.0
    assert quote.change == 12.5
    assert quote.change_percent == 0.74
    assert quote.turnover == 4560000000.0
    assert quote.turnover_rate == 1.2
    assert quote.market_cap == 2120000000000.0
    assert quote.timestamp == datetime(2026, 4, 6, 15, 0, 0)


def test_get_quote_falls_back_to_sina_quote(monkeypatch) -> None:
    fake_ak = SimpleNamespace(stock_individual_spot_xq=lambda symbol: [])
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    provider = AkshareStockProvider(now=lambda: datetime(2026, 4, 6, 15, 0, 0))
    provider._requests = Mock()
    provider._requests.get.return_value = Mock(
        text='var hq_str_sh600519="贵州茅台,1675.500,1675.500,1688.000,1690.000,1670.000,0,0,120000,4560000000.000";',
        encoding="gbk",
    )

    quote = provider.get_quote("600519")

    assert quote.symbol == "600519"
    assert quote.price == 1688.0
    assert quote.change == 12.5
    assert round(quote.change_percent, 4) == round((12.5 / 1675.5) * 100, 4)


def test_get_candles_supports_daily_and_minute_intervals(monkeypatch) -> None:
    calls: list[tuple[str, str]] = []

    def fake_daily(symbol: str):
        calls.append(("daily", symbol))
        return [
            {
                "date": "2026-04-01",
                "open": 10,
                "close": 10.5,
                "high": 10.8,
                "low": 9.9,
                "volume": 1000,
                "amount": 20000,
            }
        ]

    def fake_min(symbol: str, period: str, adjust: str):
        calls.append(("minute", period))
        return [
            {
                "day": "2026-04-01 09:45:00",
                "open": 10.2,
                "close": 10.4,
                "high": 10.5,
                "low": 10.1,
                "volume": 300,
                "amount": 6000,
            }
        ]

    def fake_hist(symbol: str, period: str, start_date: str, end_date: str, adjust: str):
        calls.append(("bounded", start_date))
        return [
            {
                "日期": "2026-04-01",
                "开盘": 10,
                "收盘": 10.5,
                "最高": 10.8,
                "最低": 9.9,
                "成交量": 1000,
                "成交额": 20000,
            }
        ]

    fake_ak = SimpleNamespace(stock_zh_a_hist=fake_hist, stock_zh_a_hist_tx=fake_daily, stock_zh_a_minute=fake_min)
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    provider = AkshareStockProvider(now=lambda: datetime(2026, 4, 6, 15, 0, 0))
    day = provider.get_candles("000001", "1d", "1y")
    minute_15 = provider.get_candles("000001", "15m")
    minute_30 = provider.get_candles("000001", "30m")
    minute_60 = provider.get_candles("000001", "60m")

    assert calls[0][0] == "bounded"
    assert calls[1:] == [("minute", "15"), ("minute", "30"), ("minute", "60")]
    assert day[0].interval == "1d"
    assert day[0].timestamp == datetime(2026, 4, 1, 0, 0, 0)
    assert minute_15[0].interval == "15m"
    assert minute_15[0].timestamp == datetime(2026, 4, 1, 9, 45, 0)
    assert minute_30[0].interval == "30m"
    assert minute_60[0].interval == "60m"


def test_get_recent_news_maps_and_orders_desc(monkeypatch) -> None:
    fake_ak = SimpleNamespace(
        stock_news_em=lambda symbol: [
            {
                "发布时间": "2026-04-05 10:00:00",
                "新闻标题": "较早新闻",
                "新闻内容": "内容A",
                "文章来源": "源A",
                "新闻链接": "https://example.com/a",
            },
            {
                "发布时间": "2026-04-06 10:00:00",
                "新闻标题": "最新新闻",
                "新闻内容": "内容B",
                "文章来源": "源B",
                "新闻链接": "https://example.com/b",
            },
        ]
    )
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    provider = AkshareStockProvider()
    news = provider.get_recent_news("000001")

    assert [item.title for item in news] == ["最新新闻", "较早新闻"]
    assert news[0].symbol == "000001"
    assert news[0].source == "源B"


def test_get_recent_news_returns_empty_on_upstream_error(monkeypatch) -> None:
    fake_ak = SimpleNamespace(stock_news_em=lambda symbol: (_ for _ in ()).throw(RuntimeError("boom")))
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    provider = AkshareStockProvider()

    assert provider.get_recent_news("000001") == []
