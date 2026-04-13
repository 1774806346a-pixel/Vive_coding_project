from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from app.ai.graph import build_analysis_graph
from app.ai.state import AnalysisState


def _default_model(prompt: dict[str, object]) -> dict[str, object]:
    question = str(prompt.get("question") or "").strip()
    if question:
        return {
            "summary": f"围绕“{question}”的补充分析暂以当前行情与新闻为参考。",
            "evidence": ["该回答受限于当前已加载上下文", "请结合更多公开信息交叉验证"],
        }
    return {
        "summary": "当前暂无模型输出，已返回占位说明。",
        "evidence": ["未配置可用分析模型"],
    }


class AnalysisService:
    def __init__(
        self,
        *,
        context_loader: Callable[[str, str], dict[str, object]],
        model: Callable[[dict[str, object]], dict[str, object]] | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._context_loader = context_loader
        self._model = model or _default_model
        self._clock = clock or (lambda: datetime.now(UTC))
        self._graph = build_analysis_graph(clock=self._clock)

    def analyze(self, *, symbol: str, interval: str) -> dict[str, object]:
        state: AnalysisState = {
            "symbol": symbol,
            "interval": interval,
            "is_follow_up": False,
            "context_loader": self._context_loader,
            "model": self._model,
        }
        result = self._graph.invoke(state)
        return self._format_output(result)

    def follow_up(
        self,
        *,
        symbol: str,
        interval: str,
        question: str,
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, object]:
        state: AnalysisState = {
            "symbol": symbol,
            "interval": interval,
            "question": question,
            "is_follow_up": True,
            "history": history or [],
            "context_loader": self._context_loader,
            "model": self._model,
        }
        result = self._graph.invoke(state)
        return self._format_output(result)

    def _format_output(self, result: AnalysisState) -> dict[str, object]:
        evidence_raw = result.get("evidence") or []
        evidence = [str(item) for item in evidence_raw] if isinstance(evidence_raw, list) else []
        relevant_news_raw = result.get("relevant_news") or []
        relevant_news = [item for item in relevant_news_raw if isinstance(item, dict)] if isinstance(relevant_news_raw, list) else []
        return {
            "summary": str(result.get("summary") or ""),
            "evidence": evidence,
            "disclaimer": str(result.get("disclaimer") or ""),
            "generatedAt": str(result.get("generated_at") or ""),
            "relevantNews": relevant_news,
        }
