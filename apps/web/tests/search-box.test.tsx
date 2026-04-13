import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";

import { track } from "@/lib/analytics";

import { SearchBox } from "../components/search-box";

vi.mock("@/lib/analytics", () => ({
  track: vi.fn(),
}));

vi.mock("next/link", () => ({
  default: ({ href, onClick, children }: { href: string; onClick?: (event: MouseEvent) => void; children: ReactNode }) => (
    <a
      href={href}
      onClick={(event) => {
        event.preventDefault();
        onClick?.(event as unknown as MouseEvent);
      }}
    >
      {children}
    </a>
  ),
}));

describe("SearchBox", () => {
  function createTestQueryClient() {
    return new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
          gcTime: 0,
        },
      },
    });
  }

  function renderWithQueryClient(ui: ReactNode) {
    const testClient = createTestQueryClient();
    return render(<QueryClientProvider client={testClient}>{ui}</QueryClientProvider>);
  }

  beforeEach(() => {
    vi.mocked(track).mockClear();
    vi.spyOn(console, "info").mockImplementation(() => undefined);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("searches stocks and links to detail page after debounce", async () => {
    const user = userEvent.setup();

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [
        { symbol: "000001", name: "平安银行", market: "A股", exchange: "SZ" },
      ],
    }) as unknown as typeof fetch;

    renderWithQueryClient(<SearchBox />);

    await user.type(screen.getByPlaceholderText("输入代码或简称"), "平安");

    expect(global.fetch).not.toHaveBeenCalled();

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /平安银行/ })).toHaveAttribute(
        "href",
        "/stock/000001",
      );
    });

    expect(track).toHaveBeenCalledWith("search_submit", { query: "平安" });

    await user.click(screen.getByRole("link", { name: /平安银行/ }));

    expect(track).toHaveBeenCalledWith("search_result_click", {
      symbol: "000001",
      name: "平安银行",
      source: "search_box",
    });
  });

  it("shows explicit empty-state message when no stocks are found", async () => {
    const user = userEvent.setup();

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [],
    }) as unknown as typeof fetch;

    renderWithQueryClient(<SearchBox />);

    await user.type(screen.getByPlaceholderText("输入代码或简称"), "不存在");

    expect(global.fetch).not.toHaveBeenCalled();

    await waitFor(() => {
      expect(screen.getByText("未找到匹配的股票，请尝试代码或简称。")).toBeInTheDocument();
    });

    expect(track).toHaveBeenCalledWith("search_submit", { query: "不存在" });
    expect(track).toHaveBeenCalledWith("search_no_results", { query: "不存在" });
  });
});
