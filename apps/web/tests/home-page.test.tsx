import { render, screen } from "@testing-library/react";

import HomePage from "../app/page";
import { Providers } from "../components/providers";

describe("HomePage", () => {
  it("renders the a-share heading and intro", () => {
    render(
      <Providers>
        <HomePage />
      </Providers>,
    );

    expect(
      screen.getByRole("heading", { name: "A 股行情查询" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("搜索股票代码或简称，查看 K 线、指标与 AI 走势说明，快速完成一次股票分析。"),
    ).toBeInTheDocument();
  });

  it("renders default stock quick picks linking to detail pages", () => {
    render(
      <Providers>
        <HomePage />
      </Providers>,
    );

    expect(screen.getByRole("link", { name: /平安银行/ })).toHaveAttribute(
      "href",
      "/stock/000001",
    );
    expect(screen.getByRole("link", { name: /贵州茅台/ })).toHaveAttribute(
      "href",
      "/stock/600519",
    );
    expect(screen.getByRole("link", { name: /宁德时代/ })).toHaveAttribute(
      "href",
      "/stock/300750",
    );
    expect(screen.getByRole("link", { name: /万科A/ })).toHaveAttribute(
      "href",
      "/stock/000002",
    );
  });
});
