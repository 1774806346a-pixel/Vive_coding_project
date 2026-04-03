from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol


class FeedbackSource(Protocol):
    async def fetch_unprocessed(self, limit: int = 100) -> list[dict[str, Any]]:
        ...

    async def mark_processed(self, feedback_ids: list[str]) -> None:
        ...


class EvalDatasetSink(Protocol):
    async def write_records(self, records: list[dict[str, Any]]) -> None:
        ...


@dataclass(slots=True)
class EvalDatasetBuilder:
    source: FeedbackSource
    sink: EvalDatasetSink

    async def build_batch(self, limit: int = 100) -> dict[str, Any]:
        items = await self.source.fetch_unprocessed(limit=limit)
        if not items:
            return {"count": 0, "status": "empty"}

        now_iso = datetime.now(timezone.utc).isoformat()
        records: list[dict[str, Any]] = []
        processed_ids: list[str] = []
        for item in items:
            feedback_id = str(item.get("feedback_id", ""))
            if not feedback_id:
                continue
            processed_ids.append(feedback_id)
            records.append(
                {
                    "feedback_id": feedback_id,
                    "task_type": item.get("task_type"),
                    "target_type": item.get("target_type"),
                    "target_id": item.get("target_id"),
                    "feedback_type": item.get("feedback_type"),
                    "comment": item.get("comment"),
                    "trace_id": item.get("trace_id"),
                    "prompt_version": item.get("prompt_version"),
                    "model_route": item.get("model_route"),
                    "badcase_category": item.get("badcase_category", "unknown"),
                    "label_source": item.get("label_source", "user_feedback"),
                    "collected_at": now_iso,
                }
            )

        if records:
            await self.sink.write_records(records)
        if processed_ids:
            await self.source.mark_processed(processed_ids)

        return {"count": len(records), "status": "ok"}

