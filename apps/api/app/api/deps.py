from __future__ import annotations

import json
from collections.abc import Callable
from functools import lru_cache
from typing import Any

from fastapi import HTTPException

from app.core.cache import CacheRepository, InMemoryCacheRepository, RedisCacheRepository, SQLiteCacheRepository
from app.core.settings import settings
from app.providers.base import StockDataProvider


@lru_cache(maxsize=1)
def get_stock_provider() -> StockDataProvider:
    try:
        from app.providers.akshare_provider import AkshareStockProvider
        return AkshareStockProvider()
    except Exception:  # pragma: no cover - local dev fallback
        from app.providers.demo_provider import DemoStockProvider

        return DemoStockProvider()


@lru_cache(maxsize=1)
def get_cache_repository() -> CacheRepository:
    backend = settings.cache_backend.lower()
    if backend == "redis":
        return RedisCacheRepository(redis_url=settings.redis_url)
    if backend == "sqlite":
        return SQLiteCacheRepository(path=settings.sqlite_cache_path)
    return InMemoryCacheRepository()


def _fallback_analysis_model(prompt: dict[str, object]) -> dict[str, object]:
    context = prompt.get("context")
    context_dict = context if isinstance(context, dict) else {}
    quote = context_dict.get("quote")
    quote_dict = quote if isinstance(quote, dict) else {}
    indicators = context_dict.get("indicators")
    indicator_summary = ""
    if isinstance(indicators, dict):
        points = indicators.get("points")
        if isinstance(points, list) and points:
            latest = points[-1]
            if isinstance(latest, dict):
                indicator_summary = (
                    f"MA5={latest.get('ma5')}，MACD={latest.get('macd')}，RSI14={latest.get('rsi14')}"
                )
    news_summary = ""
    merged_news: list[dict[str, Any]] = []
    news_items = context_dict.get("news")
    if isinstance(news_items, list):
        merged_news.extend(item for item in news_items if isinstance(item, dict))
    web_news_items = context_dict.get("webNews")
    if isinstance(web_news_items, list):
        merged_news.extend(item for item in web_news_items if isinstance(item, dict))
    if merged_news:
        news_summary = "；".join(
            str(item.get("title") or item.get("summary") or "").strip()
            for item in merged_news[:3]
            if str(item.get("title") or item.get("summary") or "").strip()
        )
    summary = "当前已返回基于行情、指标与近期新闻的默认说明。"
    evidence = [
        f"最新价: {quote_dict.get('price', '未知')}",
        indicator_summary or "指标摘要暂不可用",
    ]
    if news_summary:
        evidence.append(f"近期新闻: {news_summary}")
    if prompt.get("mode") == "follow_up":
        question = str(prompt.get("question") or "").strip()
        history_raw = prompt.get("history") or []
        history_turns = [item for item in history_raw if isinstance(item, dict)]
        summary = f"围绕“{question}”的补充说明已基于当前股票上下文生成。"
        if news_summary:
            summary += " 已结合近期新闻线索。"
        if history_turns:
            summary += f" 已参考前序{len(history_turns)}轮追问。"
        evidence.append(f"追问问题: {question}")
        if history_turns:
            evidence.append(f"历史轮次: {len(history_turns)}")
    return {"summary": summary, "evidence": evidence}


def _build_langchain_analysis_model() -> Callable[[dict[str, object]], dict[str, object]]:
    try:
        from langchain_openai import ChatOpenAI
    except Exception:  # pragma: no cover - optional dependency path
        return _fallback_analysis_model

    if not settings.analysis_api_key:
        return _fallback_analysis_model

    chat_model = ChatOpenAI(
        model=settings.analysis_model,
        api_key=settings.analysis_api_key,
        base_url=settings.analysis_base_url,
        temperature=settings.analysis_temperature,
    )

    def invoke(prompt: dict[str, object]) -> dict[str, object]:
        serialized_prompt = json.dumps(prompt, ensure_ascii=False)
        messages = [
            (
                "system",
                "你是一个A股行情辅助分析助手。只描述数据现象、可能原因与风险提示，不构成投资建议。回答追问时要结合当前股票行情、技术指标、近期新闻，以及已有多轮问答历史。",
            ),
            ("user", serialized_prompt),
        ]
        response = chat_model.invoke(messages)
        content = getattr(response, "content", str(response))
        evidence = [f"基于{settings.analysis_model}与当前行情、指标、新闻上下文生成"]
        history_raw = prompt.get("history") or []
        history_turns = [item for item in history_raw if isinstance(item, dict)]
        if history_turns:
            evidence.append(f"已参考{len(history_turns)}轮历史追问")
        return {
            "summary": str(content),
            "evidence": evidence,
        }

    return invoke


def get_analysis_model() -> Callable[[dict[str, object]], dict[str, object]]:
    if settings.analysis_provider.lower() == "deepseek":
        return _build_langchain_analysis_model()
    return _fallback_analysis_model
