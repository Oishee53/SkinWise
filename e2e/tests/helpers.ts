import { expect, type Page } from "@playwright/test";

const PASSWORD = "a-long-test-password"; // a test value, not a real password

/** Creates a new account through the screens and waits for the safety form. */
export async function registerAndOpenSafetyForm(page: Page, name: string): Promise<string> {
  const email = `${name}-${Date.now()}@example.com`;
  await page.goto("/");
  await page.getByLabel("18 to 49").check();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("button", { name: "Check my answers" })).toBeVisible();
  return email;
}

/** Answers every warning sign "No". */
export async function answerWarningSignsNo(page: Page): Promise<void> {
  const section = page.locator('section[aria-label="Warning signs"]');
  const answers = await section.getByLabel("No", { exact: true }).all();
  expect(answers).toHaveLength(12);
  for (const answer of answers) await answer.check();
}

/** Answers the five yes/no health questions "No" and the condition question "None". */
export async function answerHealthNo(page: Page): Promise<void> {
  const section = page.locator('section[aria-label="Your health answers"]');
  const answers = await section.getByLabel("No", { exact: true }).all();
  expect(answers).toHaveLength(5);
  for (const answer of answers) await answer.check();
  await section.getByLabel("None", { exact: true }).check();
}

/** Fills the required profile answers and saves (version 1). */
export async function saveProfile(page: Page): Promise<void> {
  const profile = page.locator("section", {
    has: page.getByRole("heading", { name: "Your skin profile" }),
  });
  await profile.getByLabel("Top goal").selectOption("breakouts");
  await profile.getByLabel("Most you will pay for one product (BDT)").fill("2500");
  await profile.getByRole("group", { name: "Skin type" }).getByLabel("Oily").check();
  await profile.getByRole("button", { name: "Save profile" }).click();
  await expect(profile.getByText(/profile version/i)).toBeVisible();
}

/** Answers the safety check with every answer "No" and waits for the two buttons. */
export async function passSafetyCheck(page: Page): Promise<void> {
  await answerWarningSignsNo(page);
  const health = page.locator('section[aria-label="Your health answers"]');
  if (!(await health.locator("details").getAttribute("open"))) {
    await health.getByText("Your health answers").click();
  }
  const checked = await health.locator('input[type="radio"]:checked').count();
  if (checked < 6) await answerHealthNo(page);
  await page.getByRole("button", { name: "Check my answers" }).click();
  await expect(page.getByRole("button", { name: "I have a routine" })).toBeVisible();
}

/** Test tool (e2e stack only): moves this user's stored dates back. */
export async function ageData(page: Page, days: number): Promise<void> {
  const aged = await page.request.post("/api/test-tools/age-data", {
    data: { days, scope: "all" },
    headers: { "Content-Type": "application/json" },
  });
  expect(aged.status()).toBe(204);
}

/** Test tool: switches the fake AI off or on. */
export async function setAiDown(page: Page, down: boolean): Promise<void> {
  const response = await page.request.post("/api/test-tools/ai-mode", {
    data: { down },
    headers: { "Content-Type": "application/json" },
  });
  expect(response.status()).toBe(204);
}
