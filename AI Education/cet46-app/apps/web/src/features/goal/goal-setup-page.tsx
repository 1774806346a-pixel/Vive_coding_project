import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "@/core/api/client";
import { ErrorCard } from "@/core/components/async-state";
import { useRequireAuth } from "@/core/hooks/use-require-auth";
import { useAppStore } from "@/core/state/app-store";

export function GoalSetupPage() {
  useRequireAuth();
  const navigate = useNavigate();
  const {
    state: { accessToken }
  } = useAppStore();

  const [examType, setExamType] = useState<"cet4" | "cet6">("cet6");
  const [targetScore, setTargetScore] = useState(520);
  const [examDate, setExamDate] = useState("2026-06-13");
  const [dailyMinutes, setDailyMinutes] = useState(45);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastSaved, setLastSaved] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const response = await apiClient.saveGoal(accessToken, {
        exam_type: examType,
        target_score: targetScore,
        exam_date: examDate,
        daily_minutes: dailyMinutes
      });
      setLastSaved(response.updated_at);
      navigate("/plans");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save goal.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="page">
      <h1>Goal Setup</h1>

      <form className="panel form-grid" onSubmit={onSubmit}>
        <label className="field">
          <span>Exam Type</span>
          <select value={examType} onChange={(e) => setExamType(e.target.value as "cet4" | "cet6")}>
            <option value="cet4">CET-4</option>
            <option value="cet6">CET-6</option>
          </select>
        </label>

        <label className="field">
          <span>Target Score</span>
          <input
            type="number"
            min={425}
            max={710}
            value={targetScore}
            onChange={(e) => setTargetScore(Number(e.target.value))}
          />
        </label>

        <label className="field">
          <span>Exam Date</span>
          <input type="date" value={examDate} onChange={(e) => setExamDate(e.target.value)} />
        </label>

        <label className="field">
          <span>Daily Minutes</span>
          <input
            type="number"
            min={10}
            max={240}
            value={dailyMinutes}
            onChange={(e) => setDailyMinutes(Number(e.target.value))}
          />
        </label>

        <button className="btn btn-primary" disabled={saving} type="submit">
          {saving ? "Saving..." : "Save Goal"}
        </button>
      </form>

      {lastSaved ? <p className="success-note">Saved at: {lastSaved}</p> : null}
      {error ? <ErrorCard message={error} /> : null}
    </section>
  );
}
