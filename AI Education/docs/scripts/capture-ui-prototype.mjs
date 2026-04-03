import { chromium } from "playwright-core";
import path from "node:path";
import fs from "node:fs/promises";

const FRONTEND_URL = "http://127.0.0.1:5173";
const API_URL = "http://127.0.0.1:8000";
const OUTPUT_DIR = path.resolve("E:/codex test/docs/assets/ui");

async function ensureOutputDir() {
  await fs.mkdir(OUTPUT_DIR, { recursive: true });
}

async function capture(page, filename) {
  const target = path.join(OUTPUT_DIR, filename);
  await page.screenshot({ path: target, fullPage: true });
  return target;
}

async function main() {
  await ensureOutputDir();

  await fetch(`${API_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: "student@example.com",
      password: "demo-pass-123",
    }),
  }).catch(() => null);

  const browser = await chromium.launch({
    channel: "msedge",
    headless: true,
  });

  const context = await browser.newContext({
    viewport: { width: 1440, height: 1400 },
    colorScheme: "light",
  });
  const page = await context.newPage();

  await page.goto(`${FRONTEND_URL}/login`, { waitUntil: "networkidle" });
  await capture(page, "P01-login.png");

  await page.getByRole("button", { name: /sign in/i }).click();
  await page.waitForURL("**/goal");
  await page.waitForLoadState("networkidle");
  await capture(page, "P02-goal-setup.png");

  await page.getByRole("button", { name: /save goal/i }).click();
  await page.waitForURL("**/plans");
  await page.waitForLoadState("networkidle");
  await capture(page, "P03-study-plan.png");

  await page.getByRole("button", { name: /go to practice/i }).click();
  await page.waitForURL("**/practice");
  await page.waitForLoadState("networkidle");
  await page.locator('input[type="radio"]').first().check();
  await page.getByRole("button", { name: /submit answer/i }).click();
  await page.getByText("Attempt Result").waitFor();
  await capture(page, "P04-practice-result.png");

  await page.getByRole("button", { name: /ask for explanation/i }).click();
  await page.getByText("Explanation Result").waitFor();
  await capture(page, "P05-explanations.png");

  await page.selectOption("select", "wrong_explanation");
  await page.getByPlaceholder("Tell us what the model missed or explained poorly.").fill(
    "The explanation missed the key transition in the passage."
  );
  await page.getByRole("button", { name: /submit feedback/i }).click();
  await page.getByText(/Feedback submitted/i).waitFor();
  await capture(page, "P09-feedback.png");

  await page.goto(`${FRONTEND_URL}/assessments/writing`, { waitUntil: "networkidle" });
  await capture(page, "P06-writing-submit.png");

  await page.getByRole("button", { name: /submit for scoring/i }).click();
  await page.waitForURL("**/assessments/**");
  await page.waitForLoadState("networkidle");
  await capture(page, "P07-assessment-result.png");

  await page.getByRole("button", { name: /view weekly dashboard/i }).click();
  await page.waitForURL("**/dashboard/weekly");
  await page.waitForLoadState("networkidle");
  await capture(page, "P08-weekly-dashboard.png");

  await browser.close();
  console.log("Captured UI screenshots to:", OUTPUT_DIR);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
