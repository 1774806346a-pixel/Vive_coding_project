import { useEffect, useState } from "react";
import { apiClient } from "@/core/api/client";
import type { WeeklySummaryResponse } from "@/core/api/types";
import { DegradedBanner, ErrorCard, LoadingCard } from "@/core/components/async-state";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function WeeklyDashboardPage() {
  useRequireAuth();
  const {
    state: { accessToken }
  } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<WeeklySummaryResponse | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.getWeeklySummary(accessToken);
      setSummary(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch weekly summary.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  return (
    <section className="page">
      <div className="page-row">
        <h1>Weekly Dashboard</h1>
        <button className="btn btn-secondary" onClick={load} disabled={loading}>
          Refresh
        </button>
      </div>

      {loading ? <LoadingCard title="Loading weekly summary" /> : null}
      {error ? <ErrorCard message={error} onRetry={load} /> : null}

      {summary ? (
        <section className="panel">
          <p>Week: {summary.week_range}</p>
          <div className="metrics-grid">
            <article className="metric-card">
              <h4>Completed Tasks</h4>
              <p>{summary.completed_tasks}</p>
            </article>
            <article className="metric-card">
              <h4>Completion Rate</h4>
              <p>{(summary.completion_rate * 100).toFixed(1)}%</p>
            </article>
            <article className="metric-card">
              <h4>Accuracy Trend</h4>
              <p>{(summary.accuracy_trend * 100).toFixed(1)}%</p>
            </article>
          </div>
          <p>Weakness Tags: {summary.weakness_tags.join(", ") || "-"}</p>
          <DegradedBanner enabled={summary.ai_summary_degraded}>
            AI weekly summary is currently degraded. Base metrics remain available.
          </DegradedBanner>
          <article className="summary-card">
            <h4>AI Summary</h4>
            <p>{summary.ai_summary ?? "No AI summary available for this cycle."}</p>
          </article>
        </section>
      ) : null}
    </section>
  );
}
