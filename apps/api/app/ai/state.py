from __future__ import annotations

from collections.abc import Callable
from typing import TypedDict


DEFAULT_DISCLAIMER = (
    "以下内容基于公开市场数据、技术指标和近期信息生成，仅用于辅助理解，不构成投资建议。"
)


class AnalysisState(TypedDict, total=False):
    symbol: str
    interval: str
    question: str
    is_follow_up: bool
    context: dict[str, object]
    summary: str
    evidence: list[str]
    disclaimer: str
    generated_at: str
    history: list[dict[str, str]]
    relevant_news: list[dict[str, object]]
    context_loader: Callable[[str, str], dict[str, object]]
    model: Callable[[dict[str, object]], dict[str, object]]
