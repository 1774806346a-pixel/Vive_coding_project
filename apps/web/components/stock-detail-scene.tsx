"use client";

import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";

import { AnalysisCard } from "@/components/analysis-card";
import { CandlesChart } from "@/components/candles-chart";
import { FollowUpChat } from "@/components/follow-up-chat";
import { IndicatorPanel } from "@/components/indicator-panel";
import { NewsSection } from "@/components/news-section";
import { RetrievalDebugPanel } from "@/components/retrieval-debug-panel";
import { StockHeader } from "@/components/stock-header";
import { followUp, getAnalysis, getDetailCore, getNews, getWebNews } from "@/lib/api";
import { track } from "@/lib/analytics";
import { pushHistory } from "@/lib/storage";
import type { CandleInterval, DailyRange, StockIdentity } from "@/lib/types";

export function StockDetailScene({ symbol }: { symbol: string }) {
  const [interval, setInterval] = useState<CandleInterval>("1d");
  const [dailyRange, setDailyRange] = useState<DailyRange>("1y");
  const [fallbackMessage, setFallbackMessage] = useState<string | null>(null);
  const [submittedDebugQuestion, setSubmittedDebugQuestion] = useState("");
  const [draftDebugQuestion, setDraftDebugQuestion] = useState("");
  const lastDetailLoadKeyRef = useRef<string>("");
  const lastAnalysisSuccessKeyRef = useRef<string>("");
  const lastAnalysisFailureKeyRef = useRef<string>("");

  const stock = useMemo<StockIdentity>(
    () => ({
      symbol,
      name: symbol === "000001" ? "平安银行" : symbol,
      market: "A股",
      exchange: "SZ",
    }),
    [symbol],
  );

  const activeDailyRange = interval === "1d" ? dailyRange : undefined;
  const previewQuestion = draftDebugQuestion || submittedDebugQuestion;

  const detailCore = useQuery({
    queryKey: ["stock", symbol, "detail-core", interval, activeDailyRange ?? null],
    queryFn: () => getDetailCore(symbol, interval, activeDailyRange),
  });
  const coreReady = Boolean(detailCore.data);

  const news = useQuery({
    queryKey: ["stock", symbol, "news"],
    queryFn: () => getNews(symbol),
    enabled: coreReady,
  });
  const webNews = useQuery({
    queryKey: ["stock", symbol, "web-news", interval, activeDailyRange ?? null, previewQuestion],
    queryFn: () => getWebNews(symbol, previewQuestion),
    enabled: coreReady,
  });
  const analysis = useQuery({
    queryKey: ["stock", symbol, "analysis", interval, activeDailyRange ?? null],
    queryFn: () => getAnalysis(symbol, interval, activeDailyRange),
    enabled: coreReady,
  });
  const previewAnalysis = useQuery({
    queryKey: ["stock", symbol, "analysis-preview", interval, activeDailyRange ?? null, previewQuestion],
    queryFn: () => followUp(symbol, interval, previewQuestion, activeDailyRange),
    enabled: coreReady && Boolean(previewQuestion),
  });

  useEffect(() => {
    pushHistory(stock);
  }, [stock]);

  useEffect(() => {
    const allReady = Boolean(detailCore.data);
    if (!allReady) {
      return;
    }

    const detailKey = `${symbol}:${interval}`;
    if (detailKey === lastDetailLoadKeyRef.current) {
      return;
    }

    track("detail_load_success", { symbol, interval });
    lastDetailLoadKeyRef.current = detailKey;
  }, [symbol, interval, detailCore.data]);

  useEffect(() => {
    if (!analysis.isSuccess || !analysis.data) {
      return;
    }

    const successKey = `${symbol}:${interval}:${analysis.data.generatedAt}`;
    if (successKey === lastAnalysisSuccessKeyRef.current) {
      return;
    }

    track("analysis_success", { symbol, interval });
    lastAnalysisSuccessKeyRef.current = successKey;
  }, [symbol, interval, analysis.isSuccess, analysis.data]);

  useEffect(() => {
    if (!analysis.isError) {
      return;
    }

    const error = analysis.error;
    const message = error instanceof Error ? error.message : "unknown_error";
    const failureKey = `${symbol}:${interval}:${message}`;
    if (failureKey === lastAnalysisFailureKeyRef.current) {
      return;
    }

    track("analysis_failure", { symbol, interval, error: message });
    lastAnalysisFailureKeyRef.current = failureKey;
  }, [symbol, interval, analysis.isError, analysis.error]);

  useEffect(() => {
    if (interval === "1d") {
      return;
    }

    if (!detailCore.isError) {
      return;
    }

    track("intraday_failed_daily_fallback", { symbol, interval });
    setFallbackMessage("分钟级 K 线暂时不可用，已自动回退到日 K。");
    setInterval("1d");
  }, [detailCore.isError, symbol, interval]);

  if (detailCore.isLoading) {
    return <p>加载中...</p>;
  }

  if (!detailCore.data) {
    return <p>数据加载失败，请稍后重试。</p>;
  }

  const quote = detailCore.data.quote;
  const chartCandles = detailCore.data.candles;
  const chartIndicators = detailCore.data.indicators;

  return (
    <main style={{ maxWidth: 1080, margin: "0 auto", padding: "32px 20px", display: "grid", gap: 16 }}>
      <StockHeader stock={stock} quote={quote} />
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        {(["1d", "15m", "30m", "60m"] as const).map((value) => {
          const active = interval === value;
          return (
            <button
              key={value}
              type="button"
              aria-pressed={active}
              onClick={() => {
                if (active) {
                  return;
                }
                track("interval_switch", { symbol, interval: value });
                setInterval(value);
              }}
              style={{
                minHeight: 38,
                padding: "0 14px",
                borderRadius: 999,
                background: active ? "var(--accent)" : "var(--surface-muted)",
                color: active ? "#fff" : "var(--foreground)",
                borderColor: active ? "var(--accent)" : "var(--border)",
                fontWeight: 600,
              }}
            >
              {value === "1d" ? "日 K" : value}
            </button>
          );
        })}
      </div>
      {interval === "1d" ? (
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {(["1y", "3y", "all"] as const).map((value) => {
            const active = dailyRange === value;
            return (
              <button
                key={value}
                type="button"
                aria-pressed={active}
                onClick={() => setDailyRange(value)}
                disabled={active}
                style={{
                  minHeight: 34,
                  padding: "0 12px",
                  borderRadius: 999,
                  background: active ? "var(--accent-soft)" : "var(--surface)",
                  color: active ? "var(--accent)" : "var(--foreground-muted)",
                  borderColor: active ? "#93c5fd" : "var(--border)",
                  fontWeight: 600,
                }}
              >
                {value === "1y" ? "1年" : value === "3y" ? "3年" : "全部"}
              </button>
            );
          })}
        </div>
      ) : null}
      {fallbackMessage ? (
        <p style={{ margin: 0, padding: "14px 16px", borderRadius: "var(--radius-sm)", background: "var(--warning-soft)", borderLeft: "4px solid #f59e0b" }}>
          {fallbackMessage}
        </p>
      ) : null}
      <CandlesChart candles={chartCandles} indicators={chartIndicators} />
      <IndicatorPanel indicators={chartIndicators} />
      {analysis.data ? <AnalysisCard analysis={analysis.data} /> : <p>走势说明加载中...</p>}
      <RetrievalDebugPanel
        providerNews={news.data}
        webNews={webNews.data}
        relevantNews={previewQuestion ? previewAnalysis.data?.relevantNews : analysis.data?.relevantNews}
        activeQuestion={previewQuestion}
      />
      <NewsSection items={news.data} isLoading={news.isLoading} isError={news.isError} />
      <FollowUpChat
        symbol={symbol}
        interval={interval}
        dailyRange={activeDailyRange}
        onQuestionSubmit={(question) => {
          setSubmittedDebugQuestion(question);
          setDraftDebugQuestion("");
        }}
        onQuestionDraftChange={setDraftDebugQuestion}
      />
    </main>
  );
}
