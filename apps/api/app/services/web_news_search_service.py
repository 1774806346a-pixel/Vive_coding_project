from __future__ import annotations

from collections.abc import Callable
from html import unescape
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

from app.domain.models import WebNewsSearchResult


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._current_href = ""
        self._current_text: list[str] = []
        self.results: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        href = attr_map.get("href", "").strip()
        if href.startswith(("http://", "https://")):
            self._current_href = href
            self._current_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag != "a" or not self._current_href:
            return
        text = " ".join("".join(self._current_text).split())
        if text:
            self.results.append((self._current_href, unescape(text)))
        self._current_href = ""
        self._current_text = []

    def handle_data(self, data: str) -> None:
        if self._current_href:
            self._current_text.append(data)


class WebNewsSearchService:
    def __init__(
        self,
        search_fetcher: Callable[[str], str] | None = None,
        page_fetcher: Callable[[str], str] | None = None,
    ) -> None:
        self._search_fetcher = search_fetcher or self._fetch_search_html
        self._page_fetcher = page_fetcher or self._fetch_page_excerpt

    def search(self, stock_name: str, symbol: str, question: str = "", limit: int = 5) -> list[WebNewsSearchResult]:
        query = self.build_query(stock_name, symbol, question)
        html = self._search_fetcher(query)
        if not html:
            return []

        parser = _AnchorParser()
        try:
            parser.feed(html)
        except Exception:
            return []

        deduped: list[WebNewsSearchResult] = []
        seen_urls: set[str] = set()
        for url, title in parser.results:
            if url in seen_urls or not title:
                continue
            seen_urls.add(url)
            summary = self._page_fetcher(url)
            deduped.append(
                WebNewsSearchResult(
                    title=title,
                    summary=summary,
                    source=self._source_from_url(url),
                    url=url,
                )
            )
            if len(deduped) >= max(limit, 0):
                break
        return deduped

    @staticmethod
    def build_query(stock_name: str, symbol: str, question: str = "") -> str:
        parts = [stock_name.strip(), symbol.strip(), "A股 最新 新闻"]
        if question.strip():
            parts.append(question.strip())
        return " ".join(part for part in parts if part)

    def _fetch_search_html(self, query: str) -> str:
        request = Request(
            f"https://www.bing.com/search?q={quote_plus(query)}",
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; AShareNewsBot/1.0)",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        try:
            with urlopen(request, timeout=5) as response:
                return response.read(200_000).decode("utf-8", errors="ignore")
        except (OSError, URLError, ValueError):
            return ""

    def _fetch_page_excerpt(self, url: str) -> str:
        request = Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; AShareNewsBot/1.0)",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        try:
            with urlopen(request, timeout=5) as response:
                html = response.read(120_000).decode("utf-8", errors="ignore")
        except (OSError, URLError, ValueError):
            return ""

        class _ExcerptParser(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.meta_description = ""
                self._in_paragraph = False
                self._paragraph: list[str] = []
                self.paragraphs: list[str] = []

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                attrs_map = {key.lower(): (value or "") for key, value in attrs}
                if tag == "meta":
                    name = attrs_map.get("name", "").lower()
                    prop = attrs_map.get("property", "").lower()
                    content = attrs_map.get("content", "").strip()
                    if content and (name == "description" or prop == "og:description") and not self.meta_description:
                        self.meta_description = content
                elif tag == "p":
                    self._in_paragraph = True
                    self._paragraph = []

            def handle_endtag(self, tag: str) -> None:
                if tag == "p" and self._in_paragraph:
                    paragraph = " ".join(unescape("".join(self._paragraph)).split())
                    if paragraph:
                        self.paragraphs.append(paragraph)
                    self._in_paragraph = False
                    self._paragraph = []

            def handle_data(self, data: str) -> None:
                if self._in_paragraph:
                    self._paragraph.append(data)

        parser = _ExcerptParser()
        try:
            parser.feed(html)
        except Exception:
            return ""

        if parser.meta_description:
            return parser.meta_description[:220]
        for paragraph in parser.paragraphs:
            if len(paragraph) >= 24:
                return paragraph[:220]
        return ""

    @staticmethod
    def _source_from_url(url: str) -> str:
        sanitized = url.removeprefix("https://").removeprefix("http://")
        host = sanitized.split("/", 1)[0]
        return host or "web"
