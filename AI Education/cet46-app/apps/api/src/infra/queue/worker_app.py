from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class QueueSettings:
    broker_url: str
    result_backend: str
    default_queue: str


def _build_settings() -> QueueSettings:
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    return QueueSettings(
        broker_url=os.getenv("QUEUE_BROKER_URL", redis_url),
        result_backend=os.getenv("QUEUE_RESULT_BACKEND", redis_url),
        default_queue=os.getenv("QUEUE_DEFAULT_NAME", "cet46-default"),
    )


queue_settings = _build_settings()
