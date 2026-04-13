import re
import unicodedata

from app.domain.models import StockIdentity
from app.providers.base import StockDataProvider


class SearchService:
    def __init__(self, provider: StockDataProvider) -> None:
        self._provider = provider

    def search(self, query: str) -> list[StockIdentity]:
        normalized = self.normalize_query(query)
        return self._provider.search_stocks(normalized)

    @staticmethod
    def normalize_query(query: str) -> str:
        normalized = unicodedata.normalize("NFKC", query)
        normalized = re.sub(r"\s+", " ", normalized).strip()
        return normalized
