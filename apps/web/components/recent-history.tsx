"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { listHistory } from "@/lib/storage";
import type { StockIdentity } from "@/lib/types";

export function RecentHistory() {
  const [items, setItems] = useState<StockIdentity[]>([]);

  useEffect(() => {
    setItems(listHistory());
  }, []);

  return (
    <section
      style={{
        display: "grid",
        gap: 14,
        padding: "24px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "grid", gap: 4 }}>
        <h2 style={{ margin: 0 }}>最近浏览</h2>
        <p style={{ margin: 0, color: "var(--foreground-muted)", fontSize: 14 }}>继续查看你最近打开过的股票。</p>
      </div>
      {items.length === 0 ? (
        <p style={{ margin: 0, color: "var(--foreground-muted)" }}>暂无浏览记录</p>
      ) : null}
      <ul style={{ display: "grid", gap: 10, padding: 0, listStyle: "none", margin: 0 }}>
        {items.map((item) => (
          <li key={item.symbol}>
            <Link
              href={`/stock/${item.symbol}`}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 12,
                padding: "14px 16px",
                borderRadius: "var(--radius-sm)",
                background: "var(--surface-muted)",
                border: "1px solid var(--border)",
              }}
            >
              <span style={{ color: "var(--foreground)" }}>{item.name}</span>
              <span style={{ color: "var(--foreground-muted)", fontSize: 14 }}>{item.symbol}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
