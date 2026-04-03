from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from modules.ai.types import TaskType


@dataclass(slots=True)
class RetrievalResult:
    retrieval_version: str
    chunks: list[dict[str, Any]]


RetrieverCallable = Callable[[TaskType, dict[str, Any]], RetrievalResult]


class RetrievalService:
    """Task-aware retrieval abstraction for explanations and knowledge grounding."""

    def __init__(self, retrieval_version: str = "rag_v1") -> None:
        self._retrieval_version = retrieval_version
        self._retriever: RetrieverCallable | None = None

    def set_retriever(self, retriever: RetrieverCallable) -> None:
        self._retriever = retriever

    async def retrieve(self, *, task_type: TaskType, payload: dict[str, Any]) -> dict[str, Any]:
        if not self._retriever:
            return {"retrieval_version": self._retrieval_version, "chunks": []}
        result = self._retriever(task_type, payload)
        return {"retrieval_version": result.retrieval_version, "chunks": result.chunks}
