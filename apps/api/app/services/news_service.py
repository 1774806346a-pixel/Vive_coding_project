from __future__ import annotations

from collections.abc import Callable
from html import unescape
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.request import Request, urlopen

from app.domain.models import NewsItem
from app.providers.base import StockDataProvider


class _PageSummaryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self._in_paragraph = False
        self._current_paragraph: list[str] = []
        self.title_parts: list[str] = []
        self.meta_description = ""
        self.paragraphs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        normalized_attrs = {key.lower(): (value or "") for key, value in attrs}
        if tag == "title":
            self._in_title = True
        if tag == "p":
            self._in_paragraph = True
            self._current_paragraph = []
        if tag != "meta":
            return
        name = normalized_attrs.get("name", "").lower()
        prop = normalized_attrs.get("property", "").lower()
        content = normalized_attrs.get("content", "").strip()
        if content and (name == "description" or prop == "og:description") and not self.meta_description:
            self.meta_description = content

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "p" and self._in_paragraph:
            paragraph = _normalize_text("".join(self._current_paragraph))
            if paragraph:
                self.paragraphs.append(paragraph)
            self._current_paragraph = []
            self._in_paragraph = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_paragraph:
            self._current_paragraph.append(data)


def _normalize_text(value: str) -> str:
    return " ".join(unescape(value).split())


def _trim_text(value: str, max_length: int = 220) -> str:
    normalized = _normalize_text(value)
    if len(normalized) <= max_length:
        return normalized
    return f"{normalized[: max_length - 1].rstrip()}…"


def _fetch_page_excerpt(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        return ""

    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; AShareNewsBot/1.0)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urlopen(request, timeout=5) as response:
            content_type = str(response.headers.get("Content-Type", "")).lower()
            if "html" not in content_type and content_type:
                return ""
            html = response.read(120_000).decode("utf-8", errors="ignore")
    except (OSError, URLError, ValueError):
        return ""

    parser = _PageSummaryParser()
    try:
        parser.feed(html)
    except Exception:
        return ""

    candidates = [
        parser.meta_description,
        next((paragraph for paragraph in parser.paragraphs if len(paragraph) >= 24), ""),
        _normalize_text("".join(parser.title_parts)),
    ]
    for candidate in candidates:
        if candidate:
            return _trim_text(candidate)
    return ""


def _merge_summary(existing_summary: str, crawled_excerpt: str) -> str:
    existing = _trim_text(existing_summary)
    crawled = _trim_text(crawled_excerpt)
    if not crawled:
        return existing
    if not existing:
        return crawled
    if crawled in existing:
        return existing
    if existing in crawled:
        return crawled
    return _trim_text(f"{existing} 网页摘要：{crawled}")


class NewsService:
    def __init__(
        self,
        provider: StockDataProvider,
        page_fetcher: Callable[[str], str] | None = None,
        web_enrich_limit: int = 3,
    ) -> None:
        self._provider = provider
        self._page_fetcher = page_fetcher or _fetch_page_excerpt
        self._web_enrich_limit = max(web_enrich_limit, 0)

    def get_recent_news(self, symbol: str, limit: int = 10) -> list[NewsItem]:
        news = self._provider.get_recent_news(symbol)
        ordered = sorted(news, key=lambda item: item.published_at, reverse=True)
        limited = ordered[: max(limit, 0)]
        enriched: list[NewsItem] = []
        for index, item in enumerate(limited):
            if index >= self._web_enrich_limit:
                enriched.append(item)
                continue
            crawled_excerpt = self._page_fetcher(item.url)
            enriched.append(item.model_copy(update={"summary": _merge_summary(item.summary, crawled_excerpt)}))
        return enriched
