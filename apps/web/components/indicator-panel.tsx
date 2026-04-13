"use client";

import { useState } from "react";

import { track } from "@/lib/analytics";
import type { IndicatorResponse } from "@/lib/types";

export function IndicatorPanel({ indicators }: { indicators: IndicatorResponse }) {
  const [mode, setMode] = useState<"macd" | "rsi">("macd");
  const latestPoint = indicators.points[indicators.points.length - 1];

  return (
    <section
      style={{
        display: "grid",
        gap: 14,
        padding: "20px 24px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
        <div>
          <h2 style={{ margin: 0 }}>指标概览</h2>
          <small>快速查看当前周期的核心技术指标。</small>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            aria-pressed={mode === "macd"}
            onClick={() => {
              if (mode === "macd") {
                return;
              }
              track("indicator_switch", {
                symbol: indicators.symbol,
                interval: indicators.interval,
                indicator: "macd",
              });
              setMode("macd");
            }}
            style={{
              minHeight: 38,
              padding: "0 14px",
              background: mode === "macd" ? "var(--accent)" : "var(--surface-muted)",
              color: mode === "macd" ? "#fff" : "var(--foreground)",
              borderColor: mode === "macd" ? "var(--accent)" : "var(--border)",
              fontWeight: 600,
            }}
          >
            MACD
          </button>
          <button
            type="button"
            aria-pressed={mode === "rsi"}
            onClick={() => {
              if (mode === "rsi") {
                return;
              }
              track("indicator_switch", {
                symbol: indicators.symbol,
                interval: indicators.interval,
                indicator: "rsi",
              });
              setMode("rsi");
            }}
            style={{
              minHeight: 38,
              padding: "0 14px",
              background: mode === "rsi" ? "var(--accent)" : "var(--surface-muted)",
              color: mode === "rsi" ? "#fff" : "var(--foreground)",
              borderColor: mode === "rsi" ? "var(--accent)" : "var(--border)",
              fontWeight: 600,
            }}
          >
            RSI
          </button>
        </div>
      </div>
      <div
        style={{
          padding: "16px",
          borderRadius: "var(--radius-sm)",
          background: mode === "macd" ? "var(--info-soft)" : "var(--warning-soft)",
          border: `1px solid ${mode === "macd" ? "#bfdbfe" : "#fde68a"}`,
        }}
      >
        {mode === "macd" ? <strong style={{ fontSize: 18 }}>MACD: {latestPoint?.macd ?? "-"}</strong> : <strong style={{ fontSize: 18 }}>RSI14: {latestPoint?.rsi14 ?? "-"}</strong>}
      </div>
    </section>
  );
}
