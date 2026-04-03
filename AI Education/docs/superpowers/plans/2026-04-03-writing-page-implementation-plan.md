I'm using the writing-plans skill to create the implementation plan.

# Writing Assessment Flow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) with a fresh subagent per task or superpowers:executing-plans if we stay inline. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the manual prompt ID form with an auto-fetching writing prompt and submit via `question_id`, while keeping loading, refresh, empty, and error states under tight control.

**Architecture:** We layer a small prompt-fetch state machine on top of `WritingSubmitPage` that talks to the existing `apiClient.getQuestions` + `submitWritingAssessment` contracts, keeps the prompt data isolated in hooks, and wires the submission text area to the fetched `QuestionItem`.

**Tech Stack:** React + TypeScript (Vite), the existing `apiClient` helper, CSS utility classes already in use on the writing page, and `npm run build` (TypeScript compiler) for verification.

---

### Task 1: Update the API contract to use `question_id`

**Files:**
- Modify: `E:/codex test/cet46-app/apps/web/src/core/api/types.ts`
- Modify: `E:/codex test/cet46-app/apps/web/src/core/api/client.ts`

- [ ] **Step 1: Update `AssessmentSubmitRequest`**  
  Replace `prompt_id: string` with `question_id: string` and keep `submission_text`, `source`, and `idempotency_key`. The new type should look like:

  ```ts
  export type AssessmentSubmitRequest = {
    question_id: string;
    submission_text: string;
    source: "manual_submit" | "plan_task" | "retry";
    idempotency_key: string;
  };
  ```

- [ ] **Step 2: Update `apiClient.submitWritingAssessment`**  
  Make the payload match the new shape and continue posting to `/api/v1/assessments/writing`; stub data should now emit `question_id` (e.g., reuse `payload.question_id`). The signature should stay `submitWritingAssessment(token, payload)` but the payload is typed with the new interface.

- [ ] **Step 3: Run `npm run build` (expects failure)**  
  Because `WritingSubmitPage` still passes `prompt_id`, TypeScript should now fail with a message such as `Argument of type '{ prompt_id: string; ... }' is not assignable to parameter of type 'AssessmentSubmitRequest'. Object literal may only specify known properties, and 'prompt_id' does not exist in type 'AssessmentSubmitRequest'.`

### Task 2: Refresh writing page experience

**Files:**
- Modify: `E:/codex test/cet46-app/apps/web/src/features/assessments/writing-submit-page.tsx`

- [ ] **Step 1: Add prompt-fetch state hooks**  
  Introduce state for `question`, `loadingPrompt`, and `promptError`. On mount, call a new `fetchPrompt` helper that sets `loadingPrompt = true`, clears previous errors, calls `apiClient.getQuestions(accessToken, { exam_type: "cet6", question_type: "writing", difficulty: "medium", page: 1, page_size: 1 })`, and stores the first item (or keeps it null if the list is empty). Hook `fetchPrompt` into a “Change prompt” button.

- [ ] **Step 2: Rebuild the JSX to show the prompt and states**  
  - Keep the `<section className="page">` header but replace the manual Prompt ID input with a prompt card containing the fetched writing prompt text (passage + stem) and a “Prompt ID: {question?.question_id}” badge.  
  - Show `ErrorCard` when `promptError` exists and a `state-card state-card-empty` when `!question && !loadingPrompt && !promptError`.  
  - Disable the submit button if `!question` or the prompt is still loading.
  - Include a “Change prompt” button inside the prompt card that calls `fetchPrompt` again; show a simple spinner/`"Loading..."` state when `loadingPrompt` is true.

- [ ] **Step 3: Update the submission handler**  
  - Keep the textarea bound to `submissionText` state and keep the `submitting` + `submissionError` handling.  
  - When posting, use `question.question_id`:

  ```ts
  const result = await apiClient.submitWritingAssessment(accessToken, {
    question_id: question.question_id,
    submission_text: submissionText,
    source: "manual_submit",
    idempotency_key: `idem_${Date.now()}`
  });
  ```

  Guard against the case when `question` is null by returning early and by keeping the submit button disabled earlier.

- [ ] **Step 4: Run `npm run build` (expects success)**  
  Confirm TypeScript passes now that the component and client use the new `question_id` field and the new states compile cleanly. Expect `npm run build` to finish without errors.

- [ ] **Step 5: Manual verification**  
  After the build, verify locally (or describe how to verify) that:
  - The page fetches a prompt on load and shows its stem/passage.  
  - “Change prompt” requests another question.  
  - Submission navigates to `/assessments/{assessment_id}` on success and shows an error card on failure.  
  - Errors on prompt fetch render the `ErrorCard` and leave “Change prompt” enabled.

