import asyncio
import sys
from types import SimpleNamespace

from app.api.deps import get_cache_repository, get_stock_provider
from app.core.cache import InMemoryCacheRepository, RedisCacheRepository, SQLiteCacheRepository
from app.core.settings import settings


def test_inmemory_cache_set_get_and_expire() -> None:
    cache = InMemoryCacheRepository()
    asyncio.run(cache.set("k", {"value": 1}, ttl_seconds=1))

    assert asyncio.run(cache.get("k")) == {"value": 1}

    asyncio.run(asyncio.sleep(1.1))
    assert asyncio.run(cache.get("k")) is None


class _FakeRedis:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.data.get(key)

    def setex(self, key: str, ttl: int, value: str) -> bool:
        self.data[key] = value
        return True


def test_redis_cache_repository_roundtrip() -> None:
    cache = RedisCacheRepository(redis_client=_FakeRedis())

    asyncio.run(cache.set("k", {"value": 2}, ttl_seconds=10))
    assert asyncio.run(cache.get("k")) == {"value": 2}


def test_sqlite_cache_repository_roundtrip(tmp_path) -> None:
    cache = SQLiteCacheRepository(path=str(tmp_path / "cache.sqlite3"))

    asyncio.run(cache.set("k", {"value": 3}, ttl_seconds=10))

    assert asyncio.run(cache.get("k")) == {"value": 3}


def test_sqlite_cache_repository_expires_entries(tmp_path) -> None:
    cache = SQLiteCacheRepository(path=str(tmp_path / "cache.sqlite3"))

    asyncio.run(cache.set("k", {"value": 3}, ttl_seconds=1))
    asyncio.run(asyncio.sleep(1.1))

    assert asyncio.run(cache.get("k")) is None


def test_get_cache_repository_returns_singleton_for_memory_backend() -> None:
    original_backend = settings.cache_backend
    get_cache_repository.cache_clear()
    settings.cache_backend = "memory"

    first = get_cache_repository()
    second = get_cache_repository()

    assert first is second

    settings.cache_backend = original_backend
    get_cache_repository.cache_clear()


def test_get_cache_repository_returns_sqlite_singleton(tmp_path) -> None:
    original_backend = settings.cache_backend
    original_path = settings.sqlite_cache_path
    get_cache_repository.cache_clear()
    settings.cache_backend = "sqlite"
    settings.sqlite_cache_path = str(tmp_path / "cache.sqlite3")

    first = get_cache_repository()
    second = get_cache_repository()

    assert isinstance(first, SQLiteCacheRepository)
    assert first is second

    settings.cache_backend = original_backend
    settings.sqlite_cache_path = original_path
    get_cache_repository.cache_clear()


def test_get_stock_provider_returns_singleton(monkeypatch) -> None:
    class FakeProvider:
        pass

    fake_module = SimpleNamespace(AkshareStockProvider=FakeProvider)
    monkeypatch.setitem(sys.modules, "app.providers.akshare_provider", fake_module)
    get_stock_provider.cache_clear()

    first = get_stock_provider()
    second = get_stock_provider()

    assert first is second

    get_stock_provider.cache_clear()
