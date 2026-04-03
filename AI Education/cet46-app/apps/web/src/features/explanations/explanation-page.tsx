import { FormEvent, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { apiClient } from "@/core/api/client";
import type { ExplanationResponse } from "@/core/api/types";
import { DegradedBanner, ErrorCard } from "@/core/components/async-state";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function ExplanationPage() {
  useRequireAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const {
    state: { accessToken }
  } = useAppStore();

  const [attemptId, setAttemptId] = useState(searchParams.get("attemptId") ?? "attempt_stub");
  const [questionId, setQuestionId] = useState(searchParams.get("questionId") ?? "q_stub_1");
  const [followUp, setFollowUp] = useState("Why is B incorrect?");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<ExplanationResponse | null>(null);
  const [feedbackType, setFeedbackType] = useState<"wrong_explanation" | "unsafe_output" | "other">(
    "wrong_explanation"
  );
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const result = await apiClient.createExplanation(accessToken, {
        attempt_id: attemptId,
        question_id: questionId,
        mode: "step_by_step",
        follow_up_question: followUp
      });
      setResponse(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch explanation.");
    } finally {
      setLoading(false);
    }
  }

  async function onSubmitFeedback(event: FormEvent) {
    event.preventDefault();
    if (!response) {
      return;
    }
    setFeedbackLoading(true);
    setFeedbackError(null);
    setFeedbackSuccess(null);
    try {
      const result = await apiClient.submitAiFeedback(accessToken, {
        target_type: "explanation",
        target_id: response.explanation_id,
        feedback_type: feedbackType,
        comment: feedbackComment || undefined
      });
      setFeedbackSuccess(`Feedback submitted: ${result.status}`);
      setFeedbackComment("");
    } catch (err) {
      setFeedbackError(err instanceof Error ? err.message : "Failed to submit feedback.");
    } finally {
      setFeedbackLoading(false);
    }
  }

  return (
    <section className="page">
      <h1>Explanation</h1>

      <form className="panel form-grid" onSubmit={onSubmit}>
        <label className="field">
          <span>Attempt ID</span>
          <input value={attemptId} onChange={(e) => setAttemptId(e.target.value)} />
        </label>
        <label className="field">
          <span>Question ID</span>
          <input value={questionId} onChange={(e) => setQuestionId(e.target.value)} />
        </label>
        <label className="field">
          <span>Follow-up Question</span>
          <textarea value={followUp} onChange={(e) => setFollowUp(e.target.value)} rows={3} />
        </label>
        <button className="btn btn-primary" disabled={loading} type="submit">
          {loading ? "Generating..." : "Generate Explanation"}
        </button>
      </form>

      {error ? <ErrorCard message={error} /> : null}

      {response ? (
        <section className="panel">
          <div className="page-row">
            <h3>Explanation Result</h3>
            <span className="pill">Confidence: {response.confidence.toFixed(2)}</span>
          </div>
          <DegradedBanner enabled={response.degraded}>
            Explanation is served with fallback strategy due to quality gate.
          </DegradedBanner>
          <p>{response.summary}</p>
          <ol>
            {response.steps.map((step, index) => (
              <li key={`${index}-${step}`}>{step}</li>
            ))}
          </ol>
          <p>
            <strong>Mistake analysis:</strong> {response.mistake_analysis}
          </p>
          <p>
            <strong>Next action:</strong> {response.next_action}
          </p>
          <form className="panel form-grid feedback-panel" onSubmit={onSubmitFeedback}>
            <h4>Flag This Explanation</h4>
            <label className="field">
              <span>Feedback Type</span>
              <select
                value={feedbackType}
                onChange={(e) =>
                  setFeedbackType(e.target.value as "wrong_explanation" | "unsafe_output" | "other")
                }
              >
                <option value="wrong_explanation">Wrong Explanation</option>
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
                placeholder="Tell us what looks wrong in this explanation."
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
            <button className="btn btn-primary" onClick={() => navigate("/assessments/writing")} type="button">
              Continue To Writing
            </button>
          </div>
        </section>
      ) : null}
    </section>
  );
}
