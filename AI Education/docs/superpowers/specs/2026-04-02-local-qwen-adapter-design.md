# Local Qwen Adapter Design

## Goal

- Provide a minimal `LocalQwenAdapter` capable of speaking with a configurable local OpenAI-compatible endpoint (defaults to Qwen 4B) so we can switch runtime behavior without bundling a cloud LLM.
- Keep the existing `StaticAdapter` stub for regression safety while wiring a toggle path for local development.
- Make `modules.ai.runtime.get_default_orchestrator` instantiate either adapter depending on `LOCAL_LLM_MODE`, and cover the selection logic with a deterministic test.

## Approaches

1. **Keep only `StaticAdapter`** as today and add runtime flags so future adapters can plug in later. Pros: zero new code. Cons: no local path and env handling would still live outside runtime.
2. **Wire `LocalQwenAdapter` directly into the runtime** by instantiating it when `LOCAL_LLM_MODE` equals `qwen_local`, otherwise fall back to `StaticAdapter`. Pros: minimal, covers requirements. Cons: runtime must know config details for the local path.
3. **Introduce an adapter factory/registry loader** that selects adapters by name instead of the runtime itself. Pros: more scalable but adds indirection that feels overkill today.

**Recommendation:** adopt approach 2—add a `LocalQwenAdapter` that reads `LOCAL_LLM_*` env vars to build requests, keep runtime selection simple, and cover it with targeted tests.

## Architecture

- `LocalQwenAdapter` implements the `ModelAdapter` protocol. It builds a JSON payload, sends it to `<LOCAL_LLM_BASE_URL>/chat/completions` (default `http://127.0.0.1:11434/v1`), and returns a normalized dict containing `raw_content`, `provider`, and `confidence`.
- `ModelGateway` remains responsible for registering adapters by model name and routing requests to their `generate` methods.
- `modules.ai.runtime` decides between `StaticAdapter` and `LocalQwenAdapter` based on `LOCAL_LLM_MODE`, registers both `gpt-4o-mini` and `gpt-4o`, and passes the gateway into `AIOrchestrator`.

## Data flow

1. `get_default_orchestrator` checks `LOCAL_LLM_MODE`. If it contains `qwen_local`, instantiate `LocalQwenAdapter`; otherwise instantiate `StaticAdapter`.
2. Register the chosen adapter for the supported model names in `ModelGateway`.
3. When `AIOrchestrator` calls `ModelGateway.generate`, the registered adapter either returns a canned `StaticAdapter` response or hits the local endpoint with an OpenAI-style request via `httpx.AsyncClient`.

## Error handling

- `LocalQwenAdapter.generate` uses `response.raise_for_status()` so HTTP failures bubble up as `httpx.HTTPError`.
- The request timeout defaults to `LOCAL_LLM_TIMEOUT_SECONDS` (e.g., 60s) so downstream code can retry or fall back when the local stack is unreachable.

## Testing

- Extend `apps/api/tests/ai/test_local_qwen_runtime.py` with a test that clears the `lru_cache`, ensures no `LOCAL_LLM_MODE` env var, then verifies the runtime still registers `gpt-4o`/`gpt-4o-mini` (which now maps to `StaticAdapter`).
- Keep the existing `qwen_local` test to cover the local branch.

## Assumptions

- `LOCAL_LLM_MODE` is the single toggle for runtime selection (`qwen_local` triggers the local adapter).
- The local endpoint is OpenAI compatible and accepts `/chat/completions`.
- The adapter will remain async; no real local endpoint exists in tests, so no live HTTP call will succeed in CI.
