from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.deps import get_cache_repository
from app.main import lifespan
from app.core.settings import settings


async def _noop_prewarm() -> list[str]:
    return ["000001"]


def test_lifespan_runs_prewarm_when_enabled(monkeypatch) -> None:
    called = {"value": 0}

    async def fake_prewarm() -> list[str]:
        called["value"] += 1
        return ["000001"]

    original_enabled = settings.prewarm_enabled
    original_startup = settings.prewarm_on_startup
    settings.prewarm_enabled = True
    settings.prewarm_on_startup = True
    monkeypatch.setattr("app.main.prewarm_hot_symbols", fake_prewarm)

    app = FastAPI(lifespan=lifespan)
    with TestClient(app):
        pass

    assert called["value"] == 1

    settings.prewarm_enabled = original_enabled
    settings.prewarm_on_startup = original_startup


def test_lifespan_skips_prewarm_when_disabled(monkeypatch) -> None:
    called = {"value": 0}

    async def fake_prewarm() -> list[str]:
        called["value"] += 1
        return ["000001"]

    original_enabled = settings.prewarm_enabled
    original_startup = settings.prewarm_on_startup
    settings.prewarm_enabled = False
    settings.prewarm_on_startup = True
    monkeypatch.setattr("app.main.prewarm_hot_symbols", fake_prewarm)

    app = FastAPI(lifespan=lifespan)
    with TestClient(app):
        pass

    assert called["value"] == 0

    settings.prewarm_enabled = original_enabled
    settings.prewarm_on_startup = original_startup


def test_lifespan_uses_sqlite_cache_backend(tmp_path) -> None:
    original_backend = settings.cache_backend
    original_path = settings.sqlite_cache_path
    get_cache_repository.cache_clear()
    settings.cache_backend = "sqlite"
    settings.sqlite_cache_path = str(tmp_path / "cache.sqlite3")

    cache = get_cache_repository()

    assert cache.__class__.__name__ == "SQLiteCacheRepository"

    settings.cache_backend = original_backend
    settings.sqlite_cache_path = original_path
    get_cache_repository.cache_clear()
