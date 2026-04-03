export type ApiError = {
  code: string;
  message: string;
  trace_id: string;
  retryable: boolean;
};

export type AuthRegisterRequest = {
  email: string;
  password: string;
};

export type AuthRegisterResponse = {
  user_id: string;
  access_token: string;
  refresh_token: string;
};

export type AuthLoginRequest = {
  email: string;
  password: string;
};

export type AuthLoginResponse = AuthRegisterResponse;

export type AuthMeResponse = {
  user_id: string;
  email: string;
  role: "student" | "teacher" | "admin";
  tenant_id: string;
  profile_completed: boolean;
};

export type ProfileGoalRequest = {
  exam_type: "cet4" | "cet6";
  target_score: number;
  exam_date: string;
  daily_minutes: number;
};

export type ProfileGoalResponse = {
  profile_id: string;
  updated_at: string;
};

export type LearningPlanGenerateRequest = {
  exam_type: "cet4" | "cet6";
  daily_minutes: number;
  weakness_tags: string[];
};

export type StudyTask = {
  day: number;
  task_type: string;
  duration_minutes: number;
};

export type StudyWeek = {
  week_index: number;
  focus: string;
  tasks: StudyTask[];
};

export type LearningPlanGenerateResponse = {
  plan_id: string;
  status: "draft" | "active";
  weeks: StudyWeek[];
};

export type LearningPlanCurrentResponse = {
  plan_id: string;
  plan_version: number;
  status: string;
  weeks: StudyWeek[];
};

export type QuestionsQuery = {
  exam_type: "cet4" | "cet6";
  question_type: "reading" | "listening" | "writing" | "translation" | "vocab";
  difficulty: "easy" | "medium" | "hard";
  page: number;
  page_size?: number;
};

export type QuestionItem = {
  question_id: string;
  question_subtype: "reading_mcq" | "reading_short_answer" | string;
  passage?: string | null;
  stem: string;
  options: string[];
};

export type QuestionsResponse = {
  items: QuestionItem[];
  page: number;
  page_size: number;
  total: number;
};

export type SubmitAttemptRequest = {
  question_id: string;
  user_answer: string;
  elapsed_seconds: number;
};

export type SubmitAttemptResponse = {
  attempt_id: string;
  question_subtype: string;
  is_correct: boolean;
  correct_answer: string;
  mistake_tag: string;
  mistake_book_added: boolean;
  score?: number | null;
  covered_key_points: string[];
  missed_key_points: string[];
};

export type ExplanationRequest = {
  attempt_id: string;
  question_id: string;
  mode: "standard" | "step_by_step";
  follow_up_question?: string;
};

export type ExplanationResponse = {
  explanation_id: string;
  confidence: number;
  summary: string;
  steps: string[];
  mistake_analysis: string;
  next_action: string;
  degraded: boolean;
};

export type AssessmentSubmitRequest = {
  question_id: string;
  submission_text: string;
  source: "manual_submit" | "plan_task" | "retry";
  idempotency_key: string;
};

export type AssessmentSubmitResponse = {
  assessment_id: string;
  status: "queued" | "running" | "completed" | "review_required";
};

export type AssessmentResultResponse = {
  assessment_id: string;
  status: "queued" | "running" | "completed" | "review_required" | "failed" | "expired";
  score_band: number | null;
  confidence: number | null;
  dimensions: Record<string, number> | null;
  issues: string[];
  revision_suggestions: string[];
  needs_review: boolean;
  result_version: number;
};

export type FeedbackRequest = {
  target_type: "explanation" | "writing_assessment" | "translation_assessment";
  target_id: string;
  feedback_type: "incorrect_score" | "wrong_explanation" | "unsafe_output" | "other";
  comment?: string;
};

export type FeedbackResponse = {
  feedback_id: string;
  status: "received" | "queued_for_review";
};

export type WeeklySummaryResponse = {
  week_range: string;
  completed_tasks: number;
  completion_rate: number;
  accuracy_trend: number;
  weakness_tags: string[];
  ai_summary: string | null;
  ai_summary_degraded: boolean;
};
