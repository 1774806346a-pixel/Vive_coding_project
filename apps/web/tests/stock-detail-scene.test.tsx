import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { track } from "@/lib/analytics";

import { StockDetailScene } from "../components/stock-detail-scene";

vi.mock("@/lib/analytics", () => ({
  track: vi.fn(),
}));

vi.mock("@/components/candles-chart", () => ({
  CandlesChart: () => <div data-testid="mock-candles-chart" />,
}));

describe("StockDetailScene", () => {
  beforeEach(() => {
    vi.mocked(track).mockClear();
  });

  it("renders quote, latest indicator value, analysis, and news list", async () => {
    const user = userEvent.setup();

    global.fetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          quote: {
            symbol: "000001",
            price: 12.34,
            change: 0.2,
            changePercent: 1.9,
            turnover: 120000,
            turnoverRate: 2.4,
            marketCap: 123456,
            timestamp: "2026-04-06T15:00:00",
          },
          candles: [
            {
              symbol: "000001",
              interval: "1d",
              open: 12,
              high: 12.5,
              low: 11.8,
              close: 12.34,
              volume: 1000,
              amount: 10000,
              timestamp: "2026-04-06T15:00:00",
            },
          ],
          indicators: {
            symbol: "000001",
            interval: "1d",
            points: [
              {
                timestamp: "2026-04-05T15:00:00",
                ma5: 12.1,
                ma10: 11.9,
                ma20: 11.5,
                macd: null,
                signal: 0.15,
                histogram: 0.05,
                rsi14: null,
              },
              {
                timestamp: "2026-04-06T15:00:00",
                ma5: 12.2,
                ma10: 12,
                ma20: 11.6,
                macd: 0.2,
                signal: 0.16,
                histogram: 0.04,
                rsi14: 61,
              },
            ],
          },
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          {
            symbol: "000001",
            title: "平安银行发布一季报预告",
            summary: "营收与利润保持稳健增长。",
            publishedAt: "2026-04-06T14:30:00",
            source: "财联社",
            url: "https://example.com/news/1",
          },
        ],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          {
            title: "网页搜索命中：平安银行放量分析",
            summary: "网页摘要提到成交额放大与资金回流。",
            source: "example.com",
            url: "https://example.com/web-news/1",
          },
        ],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          stock: { symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" },
          interval: "1d",
          summary: "最近走势偏强，量价配合改善。",
          evidence: ["最新价: 12.34"],
          disclaimer: "仅用于辅助理解，不构成投资建议。",
          generatedAt: "2026-04-06T15:00:00",
          relevantNews: [
            {
              title: "平安银行发布一季报预告",
              summary: "营收与利润保持稳健增长。",
              publishedAt: "2026-04-06T14:30:00",
              source: "财联社",
              url: "https://example.com/news/1",
            },
          ],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          {
            title: "网页搜索命中：追问放量分析",
            summary: "网页摘要提到本次追问与成交额变化更相关。",
            source: "example.com",
            url: "https://example.com/web-news/follow-up",
          },
        ],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          stock: { symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" },
          interval: "1d",
          summary: "预览：放量更像确认信号。",
          evidence: ["最新价: 12.34", "历史轮次: 0"],
          disclaimer: "仅用于辅助理解，不构成投资建议。",
          generatedAt: "2026-04-06T15:01:30",
          relevantNews: [
            {
              title: "网页搜索命中：追问放量分析",
              summary: "网页摘要提到本次追问与成交额变化更相关。",
              source: "example.com",
              url: "https://example.com/web-news/follow-up",
            },
          ],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          stock: { symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" },
          interval: "1d",
          summary: "结合前文来看，放量更像确认信号。",
          evidence: ["最新价: 12.34", "历史轮次: 1"],
          disclaimer: "仅用于辅助理解，不构成投资建议。",
          generatedAt: "2026-04-06T15:02:00",
          relevantNews: [
            {
              title: "网页搜索命中：追问放量分析",
              summary: "网页摘要提到本次追问与成交额变化更相关。",
              source: "example.com",
              url: "https://example.com/web-news/follow-up",
            },
          ],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          quote: {
            symbol: "000001",
            price: 12.34,
            change: 0.2,
            changePercent: 1.9,
            turnover: 120000,
            turnoverRate: 2.4,
            marketCap: 123456,
            timestamp: "2026-04-06T15:00:00",
          },
          candles: [],
          indicators: { symbol: "000001", interval: "15m", points: [] },
        }),
      }) as unknown as typeof fetch;

    render(
      <QueryClientProvider client={new QueryClient()}>
        <StockDetailScene symbol="000001" />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("最近走势偏强，量价配合改善。")).toBeInTheDocument();
    });

    expect(global.fetch).toHaveBeenNthCalledWith(1, "/api/stocks/000001/detail-core?interval=1d&range=1y", undefined);
    expect(global.fetch).toHaveBeenNthCalledWith(2, "/api/stocks/000001/news", undefined);
    expect(global.fetch).toHaveBeenNthCalledWith(3, "/api/stocks/000001/web-news", undefined);
    expect(global.fetch).toHaveBeenNthCalledWith(4, "/api/stocks/000001/analysis?interval=1d&range=1y", undefined);

    expect(track).toHaveBeenCalledWith("detail_load_success", { symbol: "000001", interval: "1d" });
    expect(track).toHaveBeenCalledWith("analysis_success", { symbol: "000001", interval: "1d" });

    await user.click(screen.getByRole("button", { name: "RSI" }));
    expect(track).toHaveBeenCalledWith("indicator_switch", {
      symbol: "000001",
      interval: "1d",
      indicator: "rsi",
    });

    expect(screen.getByRole("button", { name: "日 K" })).toBeInTheDocument();
    expect(screen.getByText("12.34")).toBeInTheDocument();
    expect(screen.getByText("RSI14: 61")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "平安银行发布一季报预告" })).toHaveAttribute(
      "href",
      "https://example.com/news/1",
    );
    expect(screen.getByText(/财联社/)).toBeInTheDocument();
    expect(screen.getByText("检索调试面板")).toBeInTheDocument();
    expect(screen.getByText("默认分析")).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText("例如：最近为什么跌？"), "放量是不是比上次更强？");

    await waitFor(() => {
      expect(global.fetch).toHaveBeenNthCalledWith(5, "/api/stocks/000001/web-news?q=%E6%94%BE%E9%87%8F%E6%98%AF%E4%B8%8D%E6%98%AF%E6%AF%94%E4%B8%8A%E6%AC%A1%E6%9B%B4%E5%BC%BA%EF%BC%9F", undefined);
    });
    expect(global.fetch).toHaveBeenNthCalledWith(
      6,
      "/api/stocks/000001/analysis/follow-up",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          interval: "1d",
          question: "放量是不是比上次更强？",
          range: "1y",
          history: [],
        }),
      }),
    );
    expect(screen.getByText("放量是不是比上次更强？")).toBeInTheDocument();
    expect(screen.getByText("预览：放量更像确认信号。")).toBeInTheDocument();
    expect(screen.getByText("网页搜索命中：追问放量分析")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "发送" }));

    await waitFor(() => {
      expect(screen.getByText("结合前文来看，放量更像确认信号。")).toBeInTheDocument();
    });
    expect(global.fetch).toHaveBeenNthCalledWith(
      7,
      "/api/stocks/000001/analysis/follow-up",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          interval: "1d",
          question: "放量是不是比上次更强？",
          range: "1y",
          history: [],
        }),
      }),
    );
    expect(track).toHaveBeenCalledWith("follow_up_send", { symbol: "000001", interval: "1d" });
    expect(track).toHaveBeenCalledWith("follow_up_success", { symbol: "000001", interval: "1d" });

    await user.click(screen.getByRole("button", { name: "15m" }));
    expect(track).toHaveBeenCalledWith("interval_switch", { symbol: "000001", interval: "15m" });
  });

  it("shows fallback text when latest indicator values are null and news is empty", async () => {
    global.fetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          quote: {
            symbol: "000001",
            price: 12.34,
            change: 0.2,
            changePercent: 1.9,
            turnover: 120000,
            turnoverRate: 2.4,
            marketCap: 123456,
            timestamp: "2026-04-06T15:00:00",
          },
          candles: [
            {
              symbol: "000001",
              interval: "1d",
              open: 12,
              high: 12.5,
              low: 11.8,
              close: 12.34,
              volume: 1000,
              amount: 10000,
              timestamp: "2026-04-06T15:00:00",
            },
          ],
          indicators: {
            symbol: "000001",
            interval: "1d",
            points: [
              {
                timestamp: "2026-04-06T15:00:00",
                ma5: null,
                ma10: null,
                ma20: null,
                macd: null,
                signal: null,
                histogram: null,
                rsi14: null,
              },
            ],
          },
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          stock: { symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" },
          interval: "1d",
          summary: "最近走势偏强，量价配合改善。",
          evidence: ["最新价: 12.34"],
          disclaimer: "仅用于辅助理解，不构成投资建议。",
          generatedAt: "2026-04-06T15:00:00",
          relevantNews: [],
        }),
      }) as unknown as typeof fetch;

    render(
      <QueryClientProvider client={new QueryClient()}>
        <StockDetailScene symbol="000001" />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("MACD: -")).toBeInTheDocument();
    });

    await waitFor(() => {
      expect(screen.getByText("暂无相关新闻。")).toBeInTheDocument();
    });
  });
});
