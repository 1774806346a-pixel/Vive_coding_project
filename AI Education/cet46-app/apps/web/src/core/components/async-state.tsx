import { PropsWithChildren } from "react";

type LoadingCardProps = {
  title?: string;
};

export function LoadingCard({ title = "Loading..." }: LoadingCardProps) {
  return (
    <section className="state-card">
      <div className="spinner" aria-hidden />
      <div>
        <h3>{title}</h3>
        <p>Fetching data from the latest pipeline.</p>
      </div>
    </section>
  );
}

type ErrorCardProps = {
  title?: string;
  message: string;
  onRetry?: () => void;
};

export function ErrorCard({ title = "Request failed", message, onRetry }: ErrorCardProps) {
  return (
    <section className="state-card state-card-error">
      <div>
        <h3>{title}</h3>
        <p>{message}</p>
      </div>
      {onRetry ? (
        <button className="btn btn-secondary" onClick={onRetry}>
          Retry
        </button>
      ) : null}
    </section>
  );
}

type DegradedBannerProps = PropsWithChildren<{
  enabled: boolean;
}>;

export function DegradedBanner({ enabled, children }: DegradedBannerProps) {
  if (!enabled) {
    return null;
  }
  return (
    <section className="degraded-banner">
      <strong>Degraded mode:</strong> {children}
    </section>
  );
}

export function EmptyCard({ title, message }: { title: string; message: string }) {
  return (
    <section className="state-card state-card-empty">
      <h3>{title}</h3>
      <p>{message}</p>
    </section>
  );
}
