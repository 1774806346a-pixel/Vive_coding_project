from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
import re
from typing import Any

from app.ai.state import AnalysisState, DEFAULT_DISCLAIMER

try:
    from langgraph.graph import END, START, StateGraph
except Exception:  # pragma: no cover - fallback when langgraph is unavailable
    END = "__end__"
    START = "__start__"
    StateGraph = None


def load_stock_context(state: AnalysisState) -> AnalysisState:
    loader = state.get("context_loader")
    if callable(loader):
        context = loader(str(state.get("symbol", "")), str(state.get("interval", "")))
    else:
        context = state.get("context", {})
    return {"context": context}


def _tokenize_query(text: str) -> list[str]:
    return [token for token in re.findall(r"[\w\u4e00-\u9fff]+", text.lower()) if len(token) >= 2]


def _select_relevant_news(context: dict[str, object], question: str = "") -> list[dict[str, object]]:
    news_items = context.get("news", []) if isinstance(context, dict) else []
    web_news_items = context.get("webNews", []) if isinstance(context, dict) else []
    merged_news = []
    if isinstance(news_items, list):
        merged_news.extend(item for item in news_items if isinstance(item, dict))
    if isinstance(web_news_items, list):
        merged_news.extend(item for item in web_news_items if isinstance(item, dict))
    candidates = merged_news
    if not candidates:
        return []

    stock = context.get("stock") if isinstance(context, dict) else {}
    stock_name = str(stock.get("name") or "") if isinstance(stock, dict) else ""
    stock_symbol = str(stock.get("symbol") or "") if isinstance(stock, dict) else ""
    query_tokens = set(_tokenize_query(f"{question} {stock_name} {stock_symbol}"))
    if not query_tokens:
        return candidates[:3]

    scored: list[tuple[int, int, dict[str, object]]] = []
    for index, item in enumerate(candidates):
        haystack = " ".join(
            [
                str(item.get("title") or ""),
                str(item.get("summary") or ""),
                str(item.get("source") or ""),
            ]
        ).lower()
        score = sum(3 if token in str(item.get("title") or "").lower() else 1 for token in query_tokens if token in haystack)
        scored.append((score, -index, item))

    ranked = [item for score, _, item in sorted(scored, key=lambda value: (value[0], value[1]), reverse=True) if score > 0]
    return (ranked or candidates)[:3]


def compose_default_summary(state: AnalysisState) -> AnalysisState:
    model = state.get("model")
    context = state.get("context", {})
    relevant_news = _select_relevant_news(context)
    prompt = {
        "mode": "default",
        "context": context,
        "relevant_news": relevant_news,
    }
    result = model(prompt) if callable(model) else {}
    summary = str(result.get("summary") or "暂无可用走势说明。")
    evidence_raw = result.get("evidence") or []
    evidence = [str(item) for item in evidence_raw] if isinstance(evidence_raw, list) else []
    return {"summary": summary, "evidence": evidence, "relevant_news": relevant_news}


def compose_follow_up_answer(state: AnalysisState) -> AnalysisState:
    model = state.get("model")
    history_raw = state.get("history") or []
    history = [
        {
            "question": str(item.get("question") or ""),
            "answer": str(item.get("answer") or ""),
        }
        for item in history_raw
        if isinstance(item, dict)
    ]
    context = state.get("context", {})
    question = str(state.get("question", ""))
    relevant_news = _select_relevant_news(context, question)
    prompt = {
        "mode": "follow_up",
        "context": context,
        "question": question,
        "history": history,
        "relevant_news": relevant_news,
    }
    result = model(prompt) if callable(model) else {}
    summary = str(result.get("summary") or "暂无可用追问说明。")
    evidence_raw = result.get("evidence") or []
    evidence = [str(item) for item in evidence_raw] if isinstance(evidence_raw, list) else []
    return {"summary": summary, "evidence": evidence, "relevant_news": relevant_news}


def apply_guardrails(state: AnalysisState) -> AnalysisState:
    disclaimer = str(state.get("disclaimer") or DEFAULT_DISCLAIMER)
    evidence = state.get("evidence") or []
    if not evidence:
        evidence = ["当前返回未包含可提取证据，请结合行情与指标自行判断。"]
    return {"disclaimer": disclaimer, "evidence": [str(item) for item in evidence]}


def return_response(
    state: AnalysisState,
    *,
    clock: Callable[[], datetime] | None = None,
) -> AnalysisState:
    now = clock() if callable(clock) else datetime.now(UTC)
    return {"generated_at": now.isoformat()}


def _route_after_context(state: AnalysisState) -> str:
    question = str(state.get("question") or "").strip()
    is_follow_up = bool(state.get("is_follow_up"))
    return "compose_follow_up_answer" if (is_follow_up or question) else "compose_default_summary"


class _FallbackGraph:
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._clock = clock

    def invoke(self, state: AnalysisState) -> AnalysisState:
        merged: AnalysisState = dict(state)
        merged.update(load_stock_context(merged))
        route = _route_after_context(merged)
        if route == "compose_follow_up_answer":
            merged.update(compose_follow_up_answer(merged))
        else:
            merged.update(compose_default_summary(merged))
        merged.update(apply_guardrails(merged))
        merged.update(return_response(merged, clock=self._clock))
        return merged


def build_analysis_graph(
    *,
    clock: Callable[[], datetime] | None = None,
) -> Any:
    if StateGraph is None:
        return _FallbackGraph(clock=clock)

    workflow = StateGraph(AnalysisState)
    workflow.add_node("load_stock_context", load_stock_context)
    workflow.add_node("compose_default_summary", compose_default_summary)
    workflow.add_node("compose_follow_up_answer", compose_follow_up_answer)
    workflow.add_node("apply_guardrails", apply_guardrails)
    workflow.add_node("return_response", lambda state: return_response(state, clock=clock))

    workflow.add_edge(START, "load_stock_context")
    workflow.add_conditional_edges(
        "load_stock_context",
        _route_after_context,
        {
            "compose_default_summary": "compose_default_summary",
            "compose_follow_up_answer": "compose_follow_up_answer",
        },
    )
    workflow.add_edge("compose_default_summary", "apply_guardrails")
    workflow.add_edge("compose_follow_up_answer", "apply_guardrails")
    workflow.add_edge("apply_guardrails", "return_response")
    workflow.add_edge("return_response", END)

    return workflow.compile()
