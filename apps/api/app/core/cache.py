from __future__ import annotations

import json
import sqlite3
import time
from abc import ABC, abstractmethod
from pathlib import Path
from threading import Lock
from typing import Any

from redis import Redis


class CacheRepository(ABC):
    @abstractmethod
    async def get(self, key: str) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        raise NotImplementedError


class InMemoryCacheRepository(CacheRepository):
    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, float]] = {}

    async def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if time.time() >= expires_at:
            self._store.pop(key, None)
            return None
        return value

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._store[key] = (value, time.time() + ttl_seconds)


class RedisCacheRepository(CacheRepository):
    def __init__(self, redis_url: str | None = None, redis_client: Redis | Any | None = None) -> None:
        if redis_client is not None:
            self._redis = redis_client
        else:
            self._redis = Redis.from_url(redis_url or "redis://localhost:6379/0")

    async def get(self, key: str) -> Any | None:
        payload = self._redis.get(key)
        if payload is None:
            return None
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8")
        return json.loads(payload)

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        payload = json.dumps(value, ensure_ascii=False)
        self._redis.setex(key, ttl_seconds, payload)


class SQLiteCacheRepository(CacheRepository):
    def __init__(
        self,
        path: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        self._lock = Lock()
        if connection is not None:
            self._connection = connection
        else:
            db_path = Path(path or "cache.sqlite3")
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(db_path, check_same_thread=False)
        self._initialize()

    def _initialize(self) -> None:
        with self._lock:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS cache_entries (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    expires_at REAL NOT NULL
                )
                """
            )
            self._connection.commit()

    async def get(self, key: str) -> Any | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT value, expires_at FROM cache_entries WHERE key = ?",
                (key,),
            ).fetchone()
            if row is None:
                return None

            payload, expires_at = row
            if time.time() >= expires_at:
                self._connection.execute("DELETE FROM cache_entries WHERE key = ?", (key,))
                self._connection.commit()
                return None

        return json.loads(payload)

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        payload = json.dumps(value, ensure_ascii=False)
        expires_at = time.time() + ttl_seconds
        with self._lock:
            self._connection.execute(
                "INSERT OR REPLACE INTO cache_entries(key, value, expires_at) VALUES (?, ?, ?)",
                (key, payload, expires_at),
            )
            self._connection.commit()
