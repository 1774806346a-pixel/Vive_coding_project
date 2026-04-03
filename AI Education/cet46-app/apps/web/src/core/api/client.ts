import {
  AssessmentResultResponse,
  AssessmentSubmitRequest,
  AssessmentSubmitResponse,
  AuthLoginRequest,
  AuthLoginResponse,
  AuthMeResponse,
  AuthRegisterRequest,
  AuthRegisterResponse,
  ExplanationRequest,
  ExplanationResponse,
  FeedbackRequest,
  FeedbackResponse,
  LearningPlanCurrentResponse,
  LearningPlanGenerateRequest,
  LearningPlanGenerateResponse,
  ProfileGoalRequest,
  ProfileGoalResponse,
  QuestionsQuery,
  QuestionsResponse,
  SubmitAttemptRequest,
  SubmitAttemptResponse,
  WeeklySummaryResponse
} from "@/core/api/types";
import { requestJson } from "@/core/api/http";

const USE_STUBS = import.meta.env.VITE_USE_STUBS === "true";

function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function createId(prefix: string) {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`;
}

async function withStub<T>(value: T, delay = 400): Promise<T> {
  await wait(delay);
  return value;
}

export const apiClient = {
  register(payload: AuthRegisterRequest) {
    if (USE_STUBS) {
      return withStub<AuthRegisterResponse>({
        user_id: createId("user"),
        access_token: "stub_access_token",
        refresh_token: "stub_refresh_token"
      });
    }
    return requestJson<AuthRegisterResponse>("/api/v1/auth/register", {
      method: "POST",
      body: payload
    });
  },

  login(payload: AuthLoginRequest) {
    if (USE_STUBS) {
      return withStub<AuthLoginResponse>({
        user_id: createId("user"),
        access_token: "stub_access_token",
        refresh_token: "stub_refresh_token"
      });
    }
    return requestJson<AuthLoginResponse>("/api/v1/auth/login", {
      method: "POST",
      body: payload
    });
  },

  getMe(token: string | null) {
    if (USE_STUBS) {
      return withStub<AuthMeResponse>({
        user_id: "user_stub",
        email: "student@example.com",
        role: "student",
        tenant_id: "tenant_default",
        profile_completed: true
      });
    }
    return requestJson<AuthMeResponse>("/api/v1/auth/me", { token });
  },

  saveGoal(token: string | null, payload: ProfileGoalRequest) {
    if (USE_STUBS) {
      return withStub<ProfileGoalResponse>({
        profile_id: createId("profile"),
        updated_at: new Date().toISOString()
      });
    }
    return requestJson<ProfileGoalResponse>("/api/v1/profile/goal", {
      method: "PUT",
      token,
      body: payload
    });
  },

  generatePlan(token: string | null, payload: LearningPlanGenerateRequest) {
    if (USE_STUBS) {
      return withStub<LearningPlanGenerateResponse>({
        plan_id: createId("plan"),
        status: "active",
        weeks: [
          {
            week_index: 1,
            focus: "grammar and reading speed",
            tasks: [
              { day: 1, task_type: "reading", duration_minutes: 30 },
              { day: 1, task_type: "writing", duration_minutes: 30 }
            ]
          }
        ]
      });
    }
    return requestJson<LearningPlanGenerateResponse>("/api/v1/learning-plans/generate", {
      method: "POST",
      token,
      body: payload
    });
  },

  getCurrentPlan(token: string | null) {
    if (USE_STUBS) {
      return withStub<LearningPlanCurrentResponse>({
        plan_id: "plan_stub",
        plan_version: 1,
        status: "active",
        weeks: [
          {
            week_index: 1,
            focus: "vocabulary and writing structure",
            tasks: [
              { day: 2, task_type: "vocab", duration_minutes: 25 },
              { day: 2, task_type: "writing", duration_minutes: 35 }
            ]
          }
        ]
      });
    }
    return requestJson<LearningPlanCurrentResponse>("/api/v1/learning-plans/current", { token });
  },

  getQuestions(token: string | null, query: QuestionsQuery) {
    if (USE_STUBS) {
      if (query.question_type === "writing") {
        return withStub<QuestionsResponse>({
          items: [
            {
              question_id: "w_stub_1",
              question_subtype: "writing_essay",
              passage:
                "Directions: Write an essay in 150-200 words on whether technology makes language learning more effective or more distracting.",
              stem: "Does technology make language learning more effective or more distracting?",
              options: []
            },
            {
              question_id: "w_stub_2",
              question_subtype: "writing_essay",
              passage:
                "Directions: Write an essay in 150-200 words on why self-discipline is essential in long-term learning.",
              stem: "Why is self-discipline essential in long-term learning?",
              options: []
            }
          ],
          page: query.page,
          page_size: query.page_size ?? 20,
          total: 2
        });
      }
      return withStub<QuestionsResponse>({
        items: [
          {
            question_id: "q_stub_1",
            question_subtype: "reading_mcq",
            passage: "A short reading passage for demonstration.",
            stem: "Choose the best answer based on context.",
            options: ["A", "B", "C", "D"]
          },
          {
            question_id: "q_stub_2",
            question_subtype: "reading_short_answer",
            passage: "A second reading passage for short-answer practice.",
            stem: "Explain why retrieval practice improves learning.",
            options: []
          }
        ],
        page: query.page,
        page_size: query.page_size ?? 20,
        total: 1
      });
    }
    const params = new URLSearchParams({
      exam_type: query.exam_type,
      question_type: query.question_type,
      difficulty: query.difficulty,
      page: String(query.page),
      page_size: String(query.page_size ?? 20)
    });
    return requestJson<QuestionsResponse>(`/api/v1/questions?${params.toString()}`, { token });
  },

  submitAttempt(token: string | null, payload: SubmitAttemptRequest) {
    if (USE_STUBS) {
      return withStub<SubmitAttemptResponse>({
        attempt_id: createId("attempt"),
        question_subtype: "reading_mcq",
        is_correct: false,
        correct_answer: "C",
        mistake_tag: "misread_constraint",
        mistake_book_added: true,
        score: null,
        covered_key_points: [],
        missed_key_points: []
      });
    }
    return requestJson<SubmitAttemptResponse>("/api/v1/question-attempts", {
      method: "POST",
      token,
      body: payload
    });
  },

  createExplanation(token: string | null, payload: ExplanationRequest) {
    if (USE_STUBS) {
      return withStub<ExplanationResponse>({
        explanation_id: createId("exp"),
        confidence: 0.81,
        summary: "Focus on transition markers before selecting the option.",
        steps: [
          "Locate the transition phrase.",
          "Check if option meaning aligns with sentence constraints.",
          "Eliminate distractors that contradict context."
        ],
        mistake_analysis: "The answer ignored a limiting phrase in the final clause.",
        next_action: "Retry 3 questions with transition-heavy stems.",
        degraded: false
      });
    }
    return requestJson<ExplanationResponse>("/api/v1/ai/explanations", {
      method: "POST",
      token,
      body: payload
    });
  },

  submitWritingAssessment(token: string | null, payload: AssessmentSubmitRequest) {
    if (USE_STUBS) {
      return withStub<AssessmentSubmitResponse>({
        assessment_id: createId("assessment"),
        status: "queued"
      });
    }
    return requestJson<AssessmentSubmitResponse>("/api/v1/assessments/writing", {
      method: "POST",
      token,
      body: payload
    });
  },

  getAssessmentResult(token: string | null, assessmentId: string) {
    if (USE_STUBS) {
      return withStub<AssessmentResultResponse>({
        assessment_id: assessmentId,
        status: "completed",
        score_band: 11.5,
        confidence: 0.77,
        dimensions: {
          content: 3.1,
          structure: 2.9,
          grammar: 2.6,
          vocab: 2.9
        },
        issues: ["Sentence-level grammar drift in paragraph 2."],
        revision_suggestions: ["Rewrite paragraph 2 with simpler tense control."],
        needs_review: false,
        result_version: 1
      });
    }
    return requestJson<AssessmentResultResponse>(`/api/v1/assessments/${assessmentId}`, { token });
  },

  submitAiFeedback(token: string | null, payload: FeedbackRequest) {
    if (USE_STUBS) {
      return withStub<FeedbackResponse>({
        feedback_id: createId("feedback"),
        status: "queued_for_review"
      });
    }
    return requestJson<FeedbackResponse>("/api/v1/feedback/ai-output", {
      method: "POST",
      token,
      body: payload
    });
  },

  getWeeklySummary(token: string | null) {
    if (USE_STUBS) {
      return withStub<WeeklySummaryResponse>({
        week_range: "2026-03-25/2026-03-31",
        completed_tasks: 12,
        completion_rate: 0.67,
        accuracy_trend: 0.09,
        weakness_tags: ["writing", "translation"],
        ai_summary: "Progress is stable. Writing grammar remains the weakest point.",
        ai_summary_degraded: false
      });
    }
    return requestJson<WeeklySummaryResponse>("/api/v1/dashboard/weekly-summary", { token });
  }
};
