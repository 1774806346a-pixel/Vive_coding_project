import { FormEvent, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { apiClient } from "@/core/api/client";
import type { AssessmentResultResponse } from "@/core/api/types";
import { ErrorCard, LoadingCard } from "@/core/components/async-state";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function AssessmentResultPage() {
  useRequireAuth();
  const navigate = useNavigate();
  const {
    state: { accessToken }
  } = useAppStore();
  const { assessmentId = "" } = useParams();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AssessmentResultResponse | null>(null);
  const [feedbackType, setFeedbackType] = useState<"incorrect_score" | "unsafe_output" | "other">(
    "incorrect_score"
  );
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.getAssessmentResult(accessToken, assessmentId);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch assessment result.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!assessmentId) {
      setError("Missing assessment ID.");
      setLoading(false);
      return;
    }
    void load();
  }, [assessmentId]);

  async function onSubmitFeedback(event: FormEvent) {
    event.preventDefault();
    if (!assessmentId) {
      return;
    }
    setFeedbackLoading(true);
    setFeedbackError(null);
    setFeedbackSuccess(null);
    try {
      const feedback = await apiClient.submitAiFeedback(accessToken, {
        target_type: "writing_assessment",
        target_id: assessmentId,
        feedback_type: feedbackType,
        comment: feedbackComment || undefined
      });
      setFeedbackSuccess(`Feedback submitted: ${feedback.status}`);
      setFeedbackComment("");
    } catch (err) {
      setFeedbackError(err instanceof Error ? err.message : "Failed to submit feedback.");
    } finally {
      setFeedbackLoading(false);
    }
  }

  return (
    <section className="page">
      <div className="page-row">
        <h1>Assessment Result</h1>
        <button className="btn btn-secondary" onClick={load} disabled={loading}>
          Refresh
        </button>
      </div>

      {loading ? <LoadingCard title="Loading assessment result" /> : null}
      {error ? <ErrorCard message={error} onRetry={load} /> : null}

      {result ? (
        <section className="panel">
          <div className="page-row">
            <p className="pill">Status: {result.status}</p>
            {result.needs_review ? <p className="pill pill-warning">Review Required</p> : null}
          </div>
          <p>Score Band: {result.score_band ?? "-"}</p>
          <p>Confidence: {result.confidence ?? "-"}</p>
          <p>Result Version: {result.result_version}</p>

          {result.dimensions ? (
            <div className="metrics-grid">
              {Object.entries(result.dimensions).map(([key, value]) => (
                <article className="metric-card" key={key}>
                  <h4>{key}</h4>
                  <p>{value}</p>
                </article>
              ))}
            </div>
          ) : null}

          <div className="split-grid">
            <article>
              <h4>Issues</h4>
              <ul>
                {result.issues.map((item, index) => (
                  <li key={`${index}-${item}`}>{item}</li>
                ))}
              </ul>
            </article>
            <article>
              <h4>Revision Suggestions</h4>
              <ul>
                {result.revision_suggestions.map((item, index) => (
                  <li key={`${index}-${item}`}>{item}</li>
                ))}
              </ul>
            </article>
          </div>
          <form className="panel form-grid feedback-panel" onSubmit={onSubmitFeedback}>
            <h4>Flag This Assessment</h4>
            <label className="field">
              <span>Feedback Type</span>
              <select
                value={feedbackType}
                onChange={(e) =>
                  setFeedbackType(e.target.value as "incorrect_score" | "unsafe_output" | "other")
                }
              >
                <option value="incorrect_score">Incorrect Score</option>
                <option value="unsafe_output">Unsafe Output</option>
                <option value="other">Other</option>
              </select>
            </label>
            <label className="field">
              <span>Comment</span>
              <textarea
                rows={3}
                value={feedbackComment}
                onChange={(e) => setFeedbackComment(e.target.value)}
                placeholder="Tell us why this score or explanation needs review."
              />
            </label>
            <div className="button-row">
              <button className="btn btn-secondary" disabled={feedbackLoading} type="submit">
                {feedbackLoading ? "Submitting..." : "Submit Feedback"}
              </button>
            </div>
            {feedbackSuccess ? <p className="success-note">{feedbackSuccess}</p> : null}
            {feedbackError ? <ErrorCard message={feedbackError} /> : null}
          </form>
          <div className="button-row">
            <button className="btn btn-primary" onClick={() => navigate("/dashboard/weekly")} type="button">
              View Weekly Dashboard
            </button>
          </div>
        </section>
      ) : null}
    </section>
  );
}
