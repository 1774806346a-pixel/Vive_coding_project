# CET46 App

This workspace contains the initial implementation scaffold for the CET46 AI learning MVP.

## Layout

- `apps/web/`
  Student-facing web app scaffold.
- `apps/api/`
  FastAPI backend scaffold.
- `docs/`
  Product and implementation documentation copied or referenced from the parent docs workspace.

## Source of Truth

Use these documents as the implementation source of truth:

- `E:/codex test/docs/cet46-ai-learning-prd.md`
- `E:/codex test/docs/cet46-ai-learning-mvp-implementation-plan.md`

## Current Working Mode

The project is being bootstrapped in parallel by separate workers with disjoint ownership:

- frontend
- backend
- data
- llm

Do not collapse these boundaries during initial integration without checking file ownership first.
