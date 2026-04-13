from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.analysis_service import AnalysisService


class FakeModel:
    def __call__(self, prompt: dict[str, object]) -> dict[str, object]:
        question = str(prompt.get("question") or "").strip()
        if question:
            return {
                "summary": f"针对追问“{question}”的补充说明。",
                "evidence": ["问题聚焦当前股票上下文", "基于最新行情与新闻摘要"],
            }
        return {
            "summary": "近期走势以震荡偏强为主，量能温和。",
            "evidence": ["日K收盘高于MA10", "MACD柱体仍在零轴上方"],
        }


def _fake_context_loader(symbol: str, interval: str) -> dict[str, object]:
    return {
        "stock": {"symbol": symbol, "name": "平安银行", "market": "A股", "exchange": "SZ"},
        "quote": {"symbol": symbol, "price": 12.34},
        "interval": interval,
        "news": [
            {
                "title": "平安银行季度业绩改善",
                "summary": "零售业务恢复，息差表现受到关注。",
                "source": "财联社",
            },
            {
                "title": "银行板块成交放量",
                "summary": "多只银行股成交额上升，市场关注资金回流。",
                "source": "证券时报",
            },
            {
                "title": "宏观流动性观察",
                "summary": "市场关注后续政策节奏。",
                "source": "经济日报",
            },
        ],
    }


def test_analyze_returns_required_fields() -> None:
    service = AnalysisService(context_loader=_fake_context_loader, model=FakeModel())

    result = service.analyze(symbol="000001", interval="1d")

    assert result["summary"] == "近期走势以震荡偏强为主，量能温和。"
    assert result["evidence"] == ["日K收盘高于MA10", "MACD柱体仍在零轴上方"]
    assert "不构成投资建议" in result["disclaimer"]
    assert "T" in result["generatedAt"]


def test_follow_up_uses_question_specific_summary() -> None:
    service = AnalysisService(context_loader=_fake_context_loader, model=FakeModel())

    result = service.follow_up(symbol="000001", interval="1d", question="今天放量意味着什么？")

    assert "今天放量意味着什么？" in result["summary"]
    assert len(result["evidence"]) == 2
    assert "不构成投资建议" in result["disclaimer"]
    assert "T" in result["generatedAt"]


class HistoryAwareModel:
    def __call__(self, prompt: dict[str, object]) -> dict[str, object]:
        history = prompt.get("history")
        history_items = history if isinstance(history, list) else []
        question = str(prompt.get("question") or "").strip()
        return {
            "summary": f"已结合{len(history_items)}轮历史回答“{question}”。",
            "evidence": [f"history_turns={len(history_items)}"],
        }


class RelevantNewsModel:
    def __call__(self, prompt: dict[str, object]) -> dict[str, object]:
        relevant_news = prompt.get("relevant_news")
        news_items = relevant_news if isinstance(relevant_news, list) else []
        titles = [str(item.get("title") or "") for item in news_items if isinstance(item, dict)]
        return {
            "summary": " | ".join(titles),
            "evidence": titles,
        }


def test_follow_up_passes_history_to_model() -> None:
    service = AnalysisService(context_loader=_fake_context_loader, model=HistoryAwareModel())

    result = service.follow_up(
        symbol="000001",
        interval="1d",
        question="这和昨天的判断一致吗？",
        history=[
            {"question": "最近为什么涨？", "answer": "因为量价配合改善。"},
            {"question": "消息面影响大吗？", "answer": "近期业绩新闻有一定催化。"},
        ],
    )

    assert "已结合2轮历史" in result["summary"]
    assert result["evidence"] == ["history_turns=2"]


def test_follow_up_prefers_question_relevant_news() -> None:
    service = AnalysisService(context_loader=_fake_context_loader, model=RelevantNewsModel())

    result = service.follow_up(symbol="000001", interval="1d", question="最近放量和成交额有什么关系？")

    assert result["evidence"][0] == "银行板块成交放量"
    assert "平安银行季度业绩改善" in result["evidence"]


def test_default_analysis_keeps_news_context_available() -> None:
    service = AnalysisService(context_loader=_fake_context_loader, model=RelevantNewsModel())

    result = service.analyze(symbol="000001", interval="1d")

    assert len(result["evidence"]) == 3
    assert "平安银行季度业绩改善" in result["evidence"]
