"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import { track } from "@/lib/analytics";
import { listFavorites, toggleFavorite } from "@/lib/storage";
import type { QuoteSnapshot, StockIdentity } from "@/lib/types";

export function StockHeader({
  stock,
  quote,
}: {
  stock: StockIdentity;
  quote: QuoteSnapshot;
}) {
  const [refreshToken, setRefreshToken] = useState(0);
  const isFavorite = useMemo(
    () => listFavorites().some((item) => item.symbol === stock.symbol),
    [stock.symbol, refreshToken],
  );
  const isUp = quote.change >= 0;

  return (
    <section
      style={{
        display: "grid",
        gap: 16,
        padding: "24px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <nav style={{ display: "flex", gap: 8, color: "var(--foreground-muted)", fontSize: 14 }}>
        <Link href="/">首页</Link>
        <span>/</span>
        <Link href="/watchlist">自选股</Link>
      </nav>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
        <div style={{ display: "grid", gap: 8 }}>
          <div style={{ display: "grid", gap: 4 }}>
            <h1 style={{ margin: 0, fontSize: 32 }}>
              {stock.name} ({stock.symbol})
            </h1>
            <small>
              {stock.market} · {stock.exchange} · 数据时间 {quote.timestamp}
            </small>
          </div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 12, flexWrap: "wrap" }}>
            <strong style={{ fontSize: 40, lineHeight: 1 }}>{quote.price}</strong>
            <span
              style={{
                padding: "6px 10px",
                borderRadius: 999,
                background: isUp ? "var(--success-soft)" : "var(--down-soft)",
                color: isUp ? "var(--success)" : "var(--down)",
                fontWeight: 700,
              }}
            >
              {quote.change >= 0 ? "+" : ""}
              {quote.change} / {quote.changePercent >= 0 ? "+" : ""}
              {quote.changePercent}%
            </span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => {
            const eventName = isFavorite ? "watchlist_remove" : "watchlist_add";
            track(eventName, { symbol: stock.symbol, name: stock.name, source: "stock_header" });
            toggleFavorite(stock);
            setRefreshToken((value) => value + 1);
          }}
          style={{
            minHeight: 44,
            padding: "0 16px",
            fontWeight: 600,
            background: isFavorite ? "var(--surface-muted)" : "var(--accent)",
            color: isFavorite ? "var(--foreground)" : "#fff",
            borderColor: isFavorite ? "var(--border)" : "var(--accent)",
          }}
        >
          {isFavorite ? "移除自选" : "加入自选"}
        </button>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12 }}>
        <div style={{ padding: "14px 16px", borderRadius: "var(--radius-sm)", background: "var(--surface-muted)", border: "1px solid var(--border)" }}>
          <small>换手率</small>
          <div style={{ marginTop: 6, fontWeight: 700 }}>{quote.turnoverRate}%</div>
        </div>
        <div style={{ padding: "14px 16px", borderRadius: "var(--radius-sm)", background: "var(--surface-muted)", border: "1px solid var(--border)" }}>
          <small>成交额</small>
          <div style={{ marginTop: 6, fontWeight: 700 }}>{quote.turnover}</div>
        </div>
        <div style={{ padding: "14px 16px", borderRadius: "var(--radius-sm)", background: "var(--surface-muted)", border: "1px solid var(--border)" }}>
          <small>市值</small>
          <div style={{ marginTop: 6, fontWeight: 700 }}>{quote.marketCap}</div>
        </div>
      </div>
    </section>
  );
}
