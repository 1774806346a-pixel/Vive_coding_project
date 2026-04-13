import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";

import WatchlistPage from "../app/watchlist/page";

vi.mock("@/lib/storage", () => ({
  listFavorites: () => [{ symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" }],
  toggleFavorite: vi.fn(),
}));

describe("WatchlistPage", () => {
  it("renders watchlist heading and quote columns", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        symbol: "000001",
        price: 12.34,
        change: 0.2,
        changePercent: 1.9,
        turnover: 120000,
        turnoverRate: 2.4,
        marketCap: 123456,
        timestamp: "2026-04-06T15:00:00",
      }),
    }) as unknown as typeof fetch;

    render(
      <QueryClientProvider client={new QueryClient()}>
        <WatchlistPage />
      </QueryClientProvider>,
    );

    expect(screen.getByRole("heading", { name: "自选股" })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("12.34")).toBeInTheDocument();
    });

    expect(screen.getByText("0.2")).toBeInTheDocument();
    expect(screen.getByText("1.9%")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "刷新行情" })).toBeInTheDocument();
  });
});
