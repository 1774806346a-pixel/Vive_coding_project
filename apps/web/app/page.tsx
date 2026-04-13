import Link from "next/link";

import { DefaultStockPicks } from "@/components/default-stock-picks";
import { RecentHistory } from "@/components/recent-history";
import { SearchBox } from "@/components/search-box";

export default function HomePage() {
  return (
    <main
      style={{
        margin: "0 auto",
        maxWidth: 1080,
        padding: "56px 20px 72px",
        display: "grid",
        gap: 24,
      }}
    >
      <header
        style={{
          display: "grid",
          gap: 16,
          padding: "32px",
          background: "var(--surface)",
          border: "1px solid var(--border)",
          borderRadius: "var(--radius-lg)",
          boxShadow: "var(--shadow-md)",
        }}
      >
        <div style={{ display: "inline-flex", width: "fit-content", padding: "6px 12px", borderRadius: 999, background: "var(--accent-soft)", color: "var(--accent)", fontWeight: 600, fontSize: 14 }}>
          A 股行情助手
        </div>
        <div style={{ display: "grid", gap: 10 }}>
          <h1 style={{ margin: 0 }}>A 股行情查询</h1>
          <p style={{ margin: 0, color: "var(--foreground-muted)", maxWidth: 720, fontSize: 16 }}>
            搜索股票代码或简称，查看 K 线、指标与 AI 走势说明，快速完成一次股票分析。
          </p>
        </div>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
          <Link
            href="/watchlist"
            style={{
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              minHeight: 42,
              padding: "0 16px",
              borderRadius: "var(--radius-sm)",
              background: "var(--accent)",
              color: "#fff",
              fontWeight: 600,
              boxShadow: "var(--shadow-sm)",
            }}
          >
            查看自选股
          </Link>
        </div>
      </header>
      <DefaultStockPicks />
      <SearchBox />
      <RecentHistory />
    </main>
  );
}
