import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <section className="page page-centered">
      <article className="panel not-found">
        <h1>Page Not Found</h1>
        <p className="muted">The route does not exist in the current student workflow.</p>
        <Link className="btn btn-primary" to="/goal">
          Back to Goal Setup
        </Link>
      </article>
    </section>
  );
}
