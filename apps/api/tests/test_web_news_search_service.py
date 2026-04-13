from app.services.web_news_search_service import WebNewsSearchService


def test_build_query_includes_stock_and_question() -> None:
    query = WebNewsSearchService.build_query("平安银行", "000001", "放量和成交额有什么关系？")

    assert "平安银行" in query
    assert "000001" in query
    assert "放量和成交额有什么关系？" in query


def test_search_parses_result_links_and_page_excerpt() -> None:
    html = """
    <html><body>
      <a href="https://example.com/news-a">平安银行放量上行解读</a>
      <a href="https://example.com/news-b">平安银行季度业绩观察</a>
    </body></html>
    """

    excerpts = {
        "https://example.com/news-a": "网页提到成交额放大，资金回流明显。",
        "https://example.com/news-b": "网页提到零售业务修复。",
    }

    service = WebNewsSearchService(
        search_fetcher=lambda query: html,
        page_fetcher=lambda url: excerpts[url],
    )

    result = service.search("平安银行", "000001", "放量意味着什么？", limit=2)

    assert len(result) == 2
    assert result[0].title == "平安银行放量上行解读"
    assert result[0].summary == "网页提到成交额放大，资金回流明显。"
    assert result[0].source == "example.com"
