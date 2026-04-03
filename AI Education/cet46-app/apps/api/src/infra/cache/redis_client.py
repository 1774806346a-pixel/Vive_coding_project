from __future__ import annotations

import os
from functools import lru_cache

from redis import Redis


def _redis_url() -> str:
    return os.getenv("REDIS_URL", "redis://localhost:6379/0")


@lru_cache(maxsize=1)
def get_redis_client() -> Redis:
    return Redis.from_url(_redis_url(), decode_responses=True)


redis_client = get_redis_client()
