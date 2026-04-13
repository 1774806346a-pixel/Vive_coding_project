"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { searchStocks } from "@/lib/api";
import { track } from "@/lib/analytics";

export function SearchBox() {
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const trimmedQuery = query.trim();
  const lastTrackedSubmitRef = useRef<string>("");
  const lastTrackedNoResultsRef = useRef<string>("");

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      setDebouncedQuery(query.trim());
    }, 300);

    return () => window.clearTimeout(timeoutId);
  }, [query]);

  const searchQuery = useQuery({
    queryKey: ["stocks", "search", debouncedQuery],
    queryFn: () => searchStocks(debouncedQuery),
    enabled: debouncedQuery.length > 0,
  });

  useEffect(() => {
    if (!debouncedQuery) {
      lastTrackedSubmitRef.current = "";
      return;
    }

    if (debouncedQuery === lastTrackedSubmitRef.current) {
      return;
    }

    track("search_submit", { query: debouncedQuery });
    lastTrackedSubmitRef.current = debouncedQuery;
  }, [debouncedQuery]);

  const showEmptyState =
    debouncedQuery.length > 0 &&
    searchQuery.isFetched &&
    !searchQuery.isLoading &&
    !searchQuery.isError &&
    (searchQuery.data?.length ?? 0) === 0;

  const results = trimmedQuery.length > 0 ? searchQuery.data : [];

  useEffect(() => {
    if (!debouncedQuery) {
      lastTrackedNoResultsRef.current = "";
      return;
    }

    if (!showEmptyState || debouncedQuery === lastTrackedNoResultsRef.current) {
      return;
    }

    track("search_no_results", { query: debouncedQuery });
    lastTrackedNoResultsRef.current = debouncedQuery;
  }, [debouncedQuery, showEmptyState]);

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
        <h2 style={{ margin: 0 }}>搜索股票</h2>
        <p style={{ margin: 0, color: "var(--foreground-muted)", fontSize: 14 }}>输入股票代码或简称，快速进入详情页。</p>
      </div>
      <input
        aria-label="股票搜索"
        placeholder="输入代码或简称"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        style={{ minHeight: 48, padding: "0 14px", fontSize: 15 }}
      />
      {searchQuery.isLoading ? (
        <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--info-soft)", borderLeft: "4px solid var(--accent)", color: "var(--foreground-muted)" }}>
          搜索中...
        </p>
      ) : null}
      {searchQuery.isError ? (
        <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--danger-soft)", borderLeft: "4px solid #dc2626" }}>
          搜索失败，请稍后重试。
        </p>
      ) : null}
      {showEmptyState ? (
        <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--warning-soft)", borderLeft: "4px solid #f59e0b" }}>
          未找到匹配的股票，请尝试代码或简称。
        </p>
      ) : null}
      <ul style={{ display: "grid", gap: 10, padding: 0, listStyle: "none", margin: 0 }}>
        {results?.map((item) => (
          <li key={item.symbol}>
            <Link
              href={`/stock/${item.symbol}`}
              onClick={() =>
                track("search_result_click", {
                  symbol: item.symbol,
                  name: item.name,
                  source: "search_box",
                })
              }
              style={{
                display: "grid",
                gap: 4,
                padding: "14px 16px",
                borderRadius: "var(--radius-sm)",
                border: "1px solid var(--border)",
                background: "var(--surface-muted)",
              }}
            >
              <strong style={{ color: "var(--foreground)" }}>{item.name}</strong>
              <span style={{ color: "var(--foreground-muted)", fontSize: 14 }}>{item.symbol}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
