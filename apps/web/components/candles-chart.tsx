"use client";

import ReactECharts from "echarts-for-react";

import type { Candle, IndicatorResponse } from "@/lib/types";

export function CandlesChart({
  candles,
  indicators,
}: {
  candles: Candle[];
  indicators: IndicatorResponse;
}) {
  const option = {
    legend: { top: 0, data: ["K线", "MA5", "MA10", "MA20"] },
    tooltip: { trigger: "axis" },
    grid: { left: 16, right: 16, top: 48, bottom: 28, containLabel: true },
    xAxis: [{ type: "category", data: candles.map((item) => item.timestamp), boundaryGap: true }],
    yAxis: [{ scale: true }],
    series: [
      {
        name: "K线",
        type: "candlestick",
        itemStyle: {
          color: "#dc2626",
          color0: "#16a34a",
          borderColor: "#dc2626",
          borderColor0: "#16a34a",
        },
        data: candles.map((item) => [item.open, item.close, item.low, item.high]),
      },
      {
        name: "MA5",
        type: "line",
        smooth: true,
        symbol: "none",
        data: indicators.points.map((item) => item.ma5 ?? null),
      },
      {
        name: "MA10",
        type: "line",
        smooth: true,
        symbol: "none",
        data: indicators.points.map((item) => item.ma10 ?? null),
      },
      {
        name: "MA20",
        type: "line",
        smooth: true,
        symbol: "none",
        data: indicators.points.map((item) => item.ma20 ?? null),
      },
    ],
  };

  return (
    <section
      style={{
        display: "grid",
        gap: 12,
        padding: "20px 24px 12px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "grid", gap: 4 }}>
        <h2 style={{ margin: 0 }}>K 线走势</h2>
        <small>支持查看当前周期的价格走势与 MA 均线。</small>
      </div>
      <ReactECharts option={option} style={{ height: 420 }} />
    </section>
  );
}
