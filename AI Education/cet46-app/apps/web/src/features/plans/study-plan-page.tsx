import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "@/core/api/client";
import { EmptyCard, ErrorCard, LoadingCard } from "@/core/components/async-state";
import type { LearningPlanCurrentResponse } from "@/core/api/types";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function StudyPlanPage() {
  useRequireAuth();
  const navigate = useNavigate();
  const {
    state: { accessToken }
  } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [plan, setPlan] = useState<LearningPlanCurrentResponse | null>(null);

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const current = await apiClient.getCurrentPlan(accessToken);
      setPlan(current);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch current plan.");
    } finally {
      setLoading(false);
    }
  }

  async function regenerate() {
    setLoading(true);
    setError(null);
    try {
      await apiClient.generatePlan(accessToken, {
        exam_type: "cet6",
        daily_minutes: 45,
        weakness_tags: ["writing", "translation"]
      });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to regenerate plan.");
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <section className="page">
      <div className="page-row">
        <h1>Study Plan</h1>
        <div className="button-row">
          <button className="btn btn-secondary" onClick={regenerate} disabled={loading}>
            Regenerate Plan
          </button>
          <button className="btn btn-primary" onClick={() => navigate("/practice")} disabled={loading}>
            Go To Practice
          </button>
        </div>
      </div>

      {loading ? <LoadingCard title="Loading current plan" /> : null}
      {error ? <ErrorCard message={error} onRetry={refresh} /> : null}

      {!loading && !error && !plan ? (
        <EmptyCard title="No active plan" message="Generate a plan from the goal page first." />
      ) : null}

      {plan ? (
        <div className="plan-grid">
          {plan.weeks.map((week) => (
            <article className="panel" key={week.week_index}>
              <h3>
                Week {week.week_index}: {week.focus}
              </h3>
              <ul>
                {week.tasks.map((task, index) => (
                  <li key={`${task.task_type}-${index}`}>
                    Day {task.day} - {task.task_type} ({task.duration_minutes} mins)
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}
