import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import { AppShell } from "@/core/layout/app-shell";
import { LoginPage } from "@/features/auth/login-page";
import { GoalSetupPage } from "@/features/goal/goal-setup-page";
import { StudyPlanPage } from "@/features/plans/study-plan-page";
import { PracticePage } from "@/features/practice/practice-page";
import { ExplanationPage } from "@/features/explanations/explanation-page";
import { WritingSubmitPage } from "@/features/assessments/writing-submit-page";
import { AssessmentResultPage } from "@/features/assessments/assessment-result-page";
import { WeeklyDashboardPage } from "@/features/dashboard/weekly-dashboard-page";
import { NotFoundPage } from "@/features/system/not-found-page";

function ShellOutlet() {
  return (
    <AppShell>
      <Outlet />
    </AppShell>
  );
}

export function AppRouter() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ShellOutlet />}>
        <Route path="/goal" element={<GoalSetupPage />} />
        <Route path="/plans" element={<StudyPlanPage />} />
        <Route path="/practice" element={<PracticePage />} />
        <Route path="/explanations" element={<ExplanationPage />} />
        <Route path="/assessments/writing" element={<WritingSubmitPage />} />
        <Route path="/assessments/:assessmentId" element={<AssessmentResultPage />} />
        <Route path="/dashboard/weekly" element={<WeeklyDashboardPage />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
