import { FormEvent, useEffect, useMemo, useState } from "react";
import { apiClient } from "@/core/api/client";
import type {
  ExplanationResponse,
  QuestionItem,
  SubmitAttemptResponse
} from "@/core/api/types";
import { DegradedBanner, EmptyCard, ErrorCard, LoadingCard } from "@/core/components/async-state";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function PracticePage() {
  useRequireAuth();
  const {
    state: { accessToken }
  } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [questions, setQuestions] = useState<QuestionItem[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswer, setSelectedAnswer] = useState("");
  const [shortAnswer, setShortAnswer] = useState("");
  const [result, setResult] = useState<SubmitAttemptResponse | null>(null);
  const [explanationLoading, setExplanationLoading] = useState(false);
  const [explanationError, setExplanationError] = useState<string | null>(null);
  const [explanationResponse, setExplanationResponse] = useState<ExplanationResponse | null>(null);
  const [followUpQuestion, setFollowUpQuestion] = useState("Why is B incorrect?");
  const [feedbackType, setFeedbackType] = useState<"wrong_explanation" | "unsafe_output" | "other">(
    "wrong_explanation"
  );
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState<string | null>(null);

  const activeQuestion = useMemo(() => questions[currentIndex] ?? null, [questions, currentIndex]);

  async function loadQuestions() {
    setLoading(true);
    setError(null);
    try {
      const response = await apiClient.getQuestions(accessToken, {
        exam_type: "cet6",
        question_type: "reading",
        difficulty: "medium",
        page: 1
      });
      setQuestions(response.items);
      setCurrentIndex(0);
      setSelectedAnswer("");
      setShortAnswer("");
      setResult(null);
      setExplanationResponse(null);
      setExplanationError(null);
      setFollowUpQuestion("Why is B incorrect?");
      setExplanationLoading(false);
      setFeedbackComment("");
      setFeedbackError(null);
      setFeedbackSuccess(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch questions.");
    } finally {
      setLoading(false);
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!activeQuestion || !selectedAnswer) {
      if (!(activeQuestion?.question_subtype === "reading_short_answer" && shortAnswer.trim())) {
        return;
      }
    }
    setSubmitting(true);
    setError(null);
    try {
      const submit = await apiClient.submitAttempt(accessToken, {
        question_id: activeQuestion.question_id,
        user_answer:
          activeQuestion.question_subtype === "reading_short_answer" ? shortAnswer : selectedAnswer,
        elapsed_seconds: 34
      });
      setResult(submit);
      setFeedbackComment("");
      setFeedbackError(null);
      setFeedbackSuccess(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit attempt.");
    } finally {
      setSubmitting(false);
    }
  }

  function goNextQuestion() {
    if (currentIndex >= questions.length - 1) {
      return;
    }
    setCurrentIndex((value) => value + 1);
    setSelectedAnswer("");
    setShortAnswer("");
    setResult(null);
    setExplanationResponse(null);
    setExplanationError(null);
    setFeedbackComment("");
    setFeedbackError(null);
    setFeedbackSuccess(null);
  }

  async function requestExplanation(event: FormEvent) {
    event.preventDefault();
    if (!result || !activeQuestion) {
      return;
    }
    setExplanationLoading(true);
    setExplanationError(null);
    setExplanationResponse(null);
    try {
      const explanation = await apiClient.createExplanation(accessToken, {
        attempt_id: result.attempt_id,
        question_id: activeQuestion.question_id,
        mode: "step_by_step",
        follow_up_question: followUpQuestion.trim() || undefined
      });
      setExplanationResponse(explanation);
    } catch (err) {
      setExplanationError(err instanceof Error ? err.message : "Failed to fetch explanation.");
    } finally {
      setExplanationLoading(false);
    }
  }

  async function submitFeedback(event: FormEvent) {
    event.preventDefault();
    if (!explanationResponse) {
      return;
    }
    setFeedbackLoading(true);
    setFeedbackError(null);
    setFeedbackSuccess(null);
    try {
      const response = await apiClient.submitAiFeedback(accessToken, {
        target_type: "explanation",
        target_id: explanationResponse.explanation_id,
        feedback_type: feedbackType,
        comment: feedbackComment || undefined
      });
      setFeedbackSuccess(`Feedback submitted: ${response.status}`);
      setFeedbackComment("");
    } catch (err) {
      setFeedbackError(err instanceof Error ? err.message : "Failed to submit feedback.");
    } finally {
      setFeedbackLoading(false);
    }
  }

  useEffect(() => {
    void loadQuestions();
  }, []);

  return (
    <section className="page">
      <div className="page-row">
        <h1>Practice</h1>
        <button className="btn btn-secondary" onClick={loadQuestions} disabled={loading || submitting}>
          Refresh Questions
        </button>
      </div>
      {loading ? <LoadingCard title="Loading question set" /> : null}
      {error ? <ErrorCard message={error} onRetry={loadQuestions} /> : null}
      {!loading && !error && !activeQuestion ? (
        <EmptyCard title="No questions found" message="Adjust filters and try again." />
      ) : null}

      {activeQuestion ? (
        <form className="panel form-grid" onSubmit={onSubmit}>
          {activeQuestion.passage ? (
            <article className="panel">
              <h4>Passage</h4>
              <p>{activeQuestion.passage}</p>
            </article>
          ) : null}
          <h3>{activeQuestion.stem}</h3>
          {activeQuestion.question_subtype === "reading_short_answer" ? (
            <label className="field">
              <span>Your Answer</span>
              <textarea
                rows={5}
                value={shortAnswer}
                onChange={(event) => setShortAnswer(event.target.value)}
                placeholder="Write one or two sentences covering the key points."
              />
            </label>
          ) : (
            <div className="choice-grid">
              {activeQuestion.options.map((option) => (
                <label className="choice-item" key={option}>
                  <input
                    checked={selectedAnswer === option}
                    name="answer"
                    onChange={() => setSelectedAnswer(option)}
                    type="radio"
                    value={option}
                  />
                  <span>{option}</span>
                </label>
              ))}
            </div>
          )}
          <button
            className="btn btn-primary"
            disabled={
              submitting ||
              (activeQuestion.question_subtype === "reading_short_answer"
                ? !shortAnswer.trim()
                : !selectedAnswer)
            }
            type="submit"
          >
            {submitting ? "Submitting..." : "Submit Answer"}
          </button>
        </form>
      ) : null}

      {result ? (
        <>
          <section className="panel">
            <h3>Attempt Result</h3>
            <p>Correct: {String(result.is_correct)}</p>
            <p>Correct Answer: {result.correct_answer}</p>
            <p>Mistake Tag: {result.mistake_tag}</p>
            <p>Mistake Book Added: {String(result.mistake_book_added)}</p>
            {result.question_subtype === "reading_short_answer" ? (
              <>
                <p>Score: {result.score ?? "-"}</p>
                <p>Covered Key Points: {result.covered_key_points.join(", ") || "-"}</p>
                <p>Missed Key Points: {result.missed_key_points.join(", ") || "-"}</p>
              </>
            ) : null}
          </section>
          <section className="panel">
            <div className="page-row">
              <h3>AI Explanation</h3>
              <span className="muted">Ask the AI for a step-by-step breakdown.</span>
            </div>
            <form className="form-grid" onSubmit={requestExplanation}>
              <label className="field">
                <span>Follow-up question</span>
                <textarea
                  rows={3}
                  value={followUpQuestion}
                  onChange={(event) => setFollowUpQuestion(event.target.value)}
                  placeholder="Ask for extra clarity (optional)."
                />
              </label>
              <div className="button-row">
                <button className="btn btn-primary" disabled={explanationLoading} type="submit">
                  {explanationLoading ? "Generating..." : "Ask For Explanation"}
                </button>
              </div>
            </form>
            {explanationError ? <ErrorCard message={explanationError} /> : null}
          </section>
          {explanationResponse ? (
            <section className="panel">
              <div className="page-row">
                <h3>Explanation Result</h3>
                <span className="pill">Confidence: {explanationResponse.confidence.toFixed(2)}</span>
              </div>
              <DegradedBanner enabled={explanationResponse.degraded}>
                Explanation is served with fallback strategy due to quality gate.
              </DegradedBanner>
              <p>{explanationResponse.summary}</p>
              <ol>
                {explanationResponse.steps.map((step, index) => (
                  <li key={`${index}-${step}`}>{step}</li>
                ))}
              </ol>
              <p>
                <strong>Mistake analysis:</strong> {explanationResponse.mistake_analysis}
              </p>
              <p>
                <strong>Next action:</strong> {explanationResponse.next_action}
              </p>
              <form className="panel form-grid feedback-panel" onSubmit={submitFeedback}>
                <h4>Flag This Explanation</h4>
                <label className="field">
                  <span>Feedback Type</span>
                  <select
                    value={feedbackType}
                    onChange={(event) =>
                      setFeedbackType(event.target.value as "wrong_explanation" | "unsafe_output" | "other")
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
                    onChange={(event) => setFeedbackComment(event.target.value)}
                    placeholder="Tell us what the model missed or explained poorly."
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
                <button
                  className="btn btn-primary"
                  onClick={goNextQuestion}
                  disabled={currentIndex >= questions.length - 1}
                  type="button"
                >
                  Next Question
                </button>
              </div>
            </section>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
