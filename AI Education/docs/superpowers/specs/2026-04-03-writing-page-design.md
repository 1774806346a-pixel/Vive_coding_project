---
title: Writing prompt page auto-fetch
date: 2026-04-03
tags: writing, assessments, frontend
---

# Writing Assessment Page Auto Prompt

## Summary
- replace the manual prompt ID input with an automatic fetch of a single CET writing prompt when the page mounts
- surface the prompt text directly on the page and keep the submission textbox focused on essay writing
- submit via the new `question_id` contract so the backend can tie the essay to the fetched prompt
- add loading/refresh/empty/error states so the writing experience stays resilient when the prompt API hiccups

## Assumptions
- we default to `exam_type: "cet6"` and `difficulty: "medium"` for the `getQuestions` call; the user can tell us otherwise after reviewing this spec
- the existing `QuestionItem.stem`/`passage` fields carry the writing instructions needed to display the prompt

## Requirements
1. On page load (and when the user clicks “Change prompt”), call `apiClient.getQuestions` with `question_type: "writing"`, `exam_type: "cet6"`, `difficulty: "medium"`, `page: 1`, and `page_size: 1`.
2. Render the first returned `QuestionItem`’s text (passage + stem) inside the Writing Assessment UI before the user starts typing.
3. Keep a refresh button that fetches another random writing prompt without requiring navigation or manual IDs.
4. Send `question_id` (not `prompt_id`) with the submission payload.
5. Surface loading, empty, and error cards/messaging for both the prompt fetch and the submission flow.

## Approach options
1. **Single fetch per refresh (recommended)** – fetch a single prompt on mount and whenever the user hits “Change prompt”; this keeps API traffic low and matches the expectation of “show me one question”. We can re-use existing `ErrorCard` for prompt failures and keep most UI logic inside `WritingSubmitPage`.
2. **Preload a small carousel of prompts** – request 3 prompts at once, display the first, and let the user “cycle” locally; this avoids hitting the API again when switching but adds state complexity for unused prompts and means the “Change prompt” call may feel slower on first load.
3. **Dedicated writing prompt endpoint** – add a new backend route that returns the next writing prompt; avoids filtering by question type on the frontend but requires backend work and a new client contract. Not ideal if we just need a quick front-end fix.

## Data flow and state
- `useEffect`/`onClick` triggers `fetchWritingPrompt`:
  - sets `promptState.loading = true`, clears errors, calls `apiClient.getQuestions`.
  - when items array contains a question, `promptState.currentQuestion = items[0]`; if empty, show a friendly “No prompts found” empty state.
  - on failure, set `promptState.error` so the `ErrorCard` can show the message and `Change prompt` is still enabled.
- Submission flow reuses `question_id` from `promptState.currentQuestion`, posts to `/api/v1/assessments/writing`, and handles success/failure exactly like today (navigate on success, show `ErrorCard` on failure).

## UI layout
- top-level `<section className="page">` remains.
- render prompt area above the textarea:
  - `<article className="panel prompt-card">` with optional passage paragraph, stem heading, and a muted line showing `Prompt ID: {question.question_id}` so the student knows what they are responding to.
  - “Change prompt” button inside the prompt card or next to it; it should read “Change prompt” and show a spinner when `promptState.loading`.
- below the prompt card, render the submission `<textarea>` and “Submit for Scoring” button (disabled if there’s no current question or if submitting).
- if prompt fetch fails, keep the submission form visible but show `ErrorCard` above or below it; the refresh button should stay active so the user can try again.
- show a placeholder message when no prompt is loaded (e.g., “Loading a writing prompt…”).

## Testing & verification
- there is no existing front-end test suite, so we will rely on `npm run build` plus manual verification of the new states.
- verify we can fetch a prompt, refresh, submit an essay, and see the error UI when the prompt request or submission fails.

