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
