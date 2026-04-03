import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "@/core/api/client";
import { ErrorCard, LoadingCard } from "@/core/components/async-state";
import { useAppStore } from "@/core/state/app-store";

export function LoginPage() {
  const navigate = useNavigate();
  const { dispatch } = useAppStore();
  const [email, setEmail] = useState("student@example.com");
  const [password, setPassword] = useState("demo-pass-123");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const login = await apiClient.login({ email, password });
      dispatch({ type: "setToken", payload: login.access_token });
      const me = await apiClient.getMe(login.access_token);
      dispatch({ type: "setCurrentUser", payload: me });
      navigate("/goal");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <section className="auth-card">
        <h1>CET46 Student Login</h1>
        <p className="muted">
          Sign in to continue with goal setup, practice, explanations, writing assessment, and weekly
          review.
        </p>
        <form onSubmit={onSubmit} className="form-grid">
          <label className="field">
            <span>Email</span>
            <input value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label className="field">
            <span>Password</span>
            <input
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              type="password"
              required
            />
          </label>
          <button className="btn btn-primary" disabled={loading} type="submit">
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </section>

      {loading ? <LoadingCard title="Authenticating" /> : null}
      {error ? <ErrorCard message={error} /> : null}
    </div>
  );
}
