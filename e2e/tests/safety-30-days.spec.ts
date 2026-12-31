import { expect, test } from "@playwright/test";

import { answerHealthNo, answerWarningSignsNo, registerAndOpenSafetyForm } from "./helpers";

test("after 30 days every health question is open and pre-filled, and the warning signs are empty", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "days");
  await answerWarningSignsNo(page);
  await answerHealthNo(page);
  await page.getByRole("button", { name: "Check my answers" }).click();
  await expect(page.getByRole("button", { name: "I have a routine" })).toBeVisible();

  // The next visit takes two clicks.
  await page.reload();
  await expect(page.getByText("Last time you answered no to everything.")).toBeVisible();
  await answerWarningSignsNo(page);
  await page.getByRole("button", { name: "No, nothing new" }).click();
  await expect(page.getByRole("button", { name: "I have a routine" })).toBeVisible();

  // Move the stored dates back 31 days (test tools are on only in the e2e project).
  const aged = await page.request.post("/api/test-tools/age-data", {
    data: { days: 31 },
    headers: { "Content-Type": "application/json" },
  });
  expect(aged.status()).toBe(204);
  await page.reload();

  await expect(page.getByText(/more than 30 days/i)).toBeVisible();
  await expect(page.getByRole("button", { name: "No, nothing new" })).toHaveCount(0);
  await expect(
    page.locator('section[aria-label="Your health answers"]').locator('input[type="radio"]:checked'),
  ).toHaveCount(6);
  await expect(page.locator('section[aria-label="Warning signs"]').locator("input:checked")).toHaveCount(0);
});
