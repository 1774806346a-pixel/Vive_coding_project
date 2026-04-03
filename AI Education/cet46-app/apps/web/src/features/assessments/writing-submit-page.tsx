import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "@/core/api/client";
import type { QuestionItem } from "@/core/api/types";
import { EmptyCard, ErrorCard, LoadingCard } from "@/core/components/async-state";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function WritingSubmitPage() {
  useRequireAuth();
  const navigate = useNavigate();
  const {
    state: { accessToken }
  } = useAppStore();

  const [question, setQuestion] = useState<QuestionItem | null>(null);
  const [questionLoading, setQuestionLoading] = useState(true);
  const [text, setText] = useState("The importance of discipline in language learning is...");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [questionError, setQuestionError] = useState<string | null>(null);

  async function loadQuestion() {
    setQuestionLoading(true);
    setQuestionError(null);
    try {
      const result = await apiClient.getQuestions(accessToken, {
        exam_type: "cet6",
        question_type: "writing",
        difficulty: "medium",
        page: 1,
        page_size: 10
      });
      if (!result.items.length) {
        setQuestion(null);
        return;
      }
      const index = Math.floor(Math.random() * result.items.length);
      setQuestion(result.items[index]);
    } catch (err) {
      setQuestionError(err instanceof Error ? err.message : "Failed to load writing question.");
    } finally {
      setQuestionLoading(false);
    }
  }

  useEffect(() => {
    void loadQuestion();
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!question) {
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const result = await apiClient.submitWritingAssessment(accessToken, {
        question_id: question.question_id,
        submission_text: text,
        source: "manual_submit",
        idempotency_key: `idem_${Date.now()}`
      });
      navigate(`/assessments/${result.assessment_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit writing.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="page">
      <h1>Writing Assessment</h1>

      {questionLoading ? <LoadingCard title="Loading writing question" /> : null}
      {questionError ? <ErrorCard message={questionError} onRetry={loadQuestion} /> : null}
      {!questionLoading && !questionError && !question ? (
        <EmptyCard title="No writing question found" message="Try loading another question in a moment." />
      ) : null}

      {question ? (
        <section className="panel">
          <div className="page-row">
            <h3>Current Writing Task</h3>
            <button className="btn btn-secondary" onClick={loadQuestion} type="button" disabled={questionLoading}>
              Load Another Question
            </button>
          </div>
          <p>{question.stem}</p>
          {question.passage ? <p className="muted">{question.passage}</p> : null}
        </section>
      ) : null}

      <form className="panel form-grid" onSubmit={onSubmit}>
        <label className="field">
          <span>Submission Text</span>
          <textarea rows={10} value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <button className="btn btn-primary" disabled={submitting || !question || questionLoading} type="submit">
          {submitting ? "Submitting..." : "Submit for Scoring"}
        </button>
      </form>

      {error ? <ErrorCard message={error} /> : null}
    </section>
  );
}
