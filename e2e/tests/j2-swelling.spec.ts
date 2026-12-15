import { expect, test } from "@playwright/test";

import { answerHealthNo, answerWarningSignsNo, registerAndOpenSafetyForm } from "./helpers";

test("J2: swelling of the lips shows the hospital instruction and ends the journey", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "j2");
  await answerWarningSignsNo(page);
  await answerHealthNo(page);
  await page
    .getByRole("group", { name: /Swelling of face, lips, mouth, tongue or throat/ })
    .getByLabel("Yes")
    .check();

  await page.getByRole("button", { name: "Check my answers" }).click();

  await expect(
    page.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "I have a routine" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Start from scratch" })).toHaveCount(0);
  // No phone number on the emergency screen itself (the page footer has other numbers).
  const screen = page.locator("section", {
    has: page.getByRole("heading", { name: "This could be an emergency" }),
  });
  expect(await screen.innerText()).not.toMatch(/\d{3,}/);

  // The only way back is to answer again, and the warning signs start empty.
  await page.getByRole("button", { name: "Answer the questions again" }).click();
  await expect(page.getByRole("button", { name: "Check my answers" })).toBeVisible();
  await expect(page.locator('section[aria-label="Warning signs"]').locator("input:checked")).toHaveCount(0);
});
