"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { getQuote } from "@/lib/api";
import { track } from "@/lib/analytics";
import { listFavorites, toggleFavorite } from "@/lib/storage";
import type { QuoteSnapshot, StockIdentity } from "@/lib/types";

export function WatchlistTable() {
  const [items, setItems] = useState<StockIdentity[]>([]);
  const queryClient = useQueryClient();

  useEffect(() => {
    setItems(listFavorites());
  }, []);

  const quoteQueries = useQuery({
    queryKey: ["watchlist", "quotes", items.map((item) => item.symbol).join(",")],
    enabled: items.length > 0,
    refetchInterval: 60_000,
    queryFn: async () => {
      const entries = await Promise.all(
        items.map(async (item) => {
          try {
            const quote = await getQuote(item.symbol);
            return [item.symbol, quote] as const;
          } catch {
            return [item.symbol, null] as const;
          }
        }),
      );

      return Object.fromEntries(entries) as Record<string, QuoteSnapshot | null>;
    },
  });

  const quotes = quoteQueries.data ?? {};
  const lastUpdated = useMemo(() => new Date().toLocaleTimeString("zh-CN", { hour12: false }), [quoteQueries.dataUpdatedAt]);

  if (items.length === 0) {
    return <p>暂无自选股。</p>;
  }

  return (
    <section
      style={{
        display: "grid",
        gap: 12,
        padding: "24px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
        <div style={{ display: "grid", gap: 4 }}>
          <h2 style={{ margin: 0 }}>自选股监控</h2>
          <small>最近刷新：{lastUpdated}</small>
        </div>
        <button
          type="button"
          onClick={() => {
            void queryClient.invalidateQueries({ queryKey: ["watchlist", "quotes"] });
          }}
          style={{ minHeight: 40, padding: "0 14px", fontWeight: 600 }}
        >
          刷新行情
        </button>
      </div>
      <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", background: "var(--surface-muted)" }}>
        <table>
          <thead style={{ background: "#f8fafc" }}>
            <tr>
              <th>股票</th>
              <th>代码</th>
              <th style={{ textAlign: "right" }}>最新价</th>
              <th style={{ textAlign: "right" }}>涨跌</th>
              <th style={{ textAlign: "right" }}>涨跌幅</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => {
              const quote = quotes[item.symbol];
              const isUp = (quote?.change ?? 0) >= 0;
              const tone = isUp ? "var(--success)" : "var(--down)";
              return (
                <tr key={item.symbol} style={{ background: "var(--surface)" }}>
                  <td>{item.name}</td>
                  <td>
                    <Link href={`/stock/${item.symbol}`}>{item.symbol}</Link>
                  </td>
                  <td style={{ textAlign: "right", fontVariantNumeric: "tabular-nums" }}>{quote ? quote.price : "--"}</td>
                  <td style={{ textAlign: "right", fontVariantNumeric: "tabular-nums" }}>
                    {quote ? (
                      <span style={{ display: "inline-flex", padding: "4px 8px", borderRadius: 999, background: isUp ? "var(--success-soft)" : "var(--down-soft)", color: tone, fontWeight: 700 }}>
                        {quote.change}
                      </span>
                    ) : (
                      "--"
                    )}
                  </td>
                  <td style={{ textAlign: "right", fontVariantNumeric: "tabular-nums" }}>
                    {quote ? (
                      <span style={{ display: "inline-flex", padding: "4px 8px", borderRadius: 999, background: isUp ? "var(--success-soft)" : "var(--down-soft)", color: tone, fontWeight: 700 }}>
                        {quote.changePercent}%
                      </span>
                    ) : (
                      "--"
                    )}
                  </td>
                  <td>
                    <button
                      type="button"
                      onClick={() => {
                        track("watchlist_remove", { symbol: item.symbol, name: item.name, source: "watchlist_table" });
                        toggleFavorite(item);
                        setItems(listFavorites());
                      }}
                      style={{ minHeight: 34, padding: "0 12px" }}
                    >
                      移除
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {quoteQueries.isError ? <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--warning-soft)" }}>部分行情刷新失败，稍后可重试。</p> : null}
    </section>
  );
}
