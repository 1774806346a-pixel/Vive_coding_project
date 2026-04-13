from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_SQLITE_CACHE_PATH = Path(__file__).resolve().parents[2] / "cache.sqlite3"


class Settings(BaseSettings):
    app_name: str = "A-share Stock API"
    cache_backend: str = "memory"
    redis_url: str = "redis://localhost:6379/0"
    sqlite_cache_path: str = str(DEFAULT_SQLITE_CACHE_PATH)
    analysis_provider: str = "deepseek"
    analysis_model: str = "deepseek-chat"
    analysis_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("ANALYSIS_API_KEY", "DEEPSEEK_API_KEY"),
    )
    analysis_base_url: str = "https://api.deepseek.com/v1"
    analysis_temperature: float = 0.2
    prewarm_enabled: bool = False
    prewarm_on_startup: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
