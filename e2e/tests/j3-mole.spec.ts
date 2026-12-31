import { expect, test } from "@playwright/test";

import { answerHealthNo, answerWarningSignsNo, registerAndOpenSafetyForm } from "./helpers";

test("J3: a mole that changed sends the user to a dermatologist, with no products", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "j3");
  await page.getByRole("checkbox", { name: /A mole that changed/ }).check();

  await page.getByRole("button", { name: "Check my answers" }).click();

  await expect(page.getByRole("heading", { name: "Please see a doctor" })).toBeVisible();
  await expect(page.getByText(/not a diagnosis/i)).toBeVisible();
  await expect(page.getByText("What to bring")).toBeVisible();
  await expect(page.getByRole("button", { name: "I have a routine" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Start from scratch" })).toHaveCount(0);
});

test("all answers no leads to the two buttons", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "proceed");
  await answerWarningSignsNo(page);
  await answerHealthNo(page);

  await page.getByRole("button", { name: "Check my answers" }).click();

  await expect(page.getByRole("button", { name: "I have a routine" })).toBeVisible();
  await page.getByRole("button", { name: "Start from scratch" }).click();
  // No profile yet: the search asks for it first.
  await expect(page.getByText("Please fill in your profile first.")).toBeVisible();
});

test("taking isotretinoin goes on with gentle basics, not to the doctor screen", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "isotretinoin");
  await answerWarningSignsNo(page);
  await answerHealthNo(page);
  await page
    .getByRole("group", { name: "Taking isotretinoin now?" })
    .getByLabel("Yes", { exact: true })
    .check();

  await page.getByRole("button", { name: "Check my answers" }).click();

  await expect(page.getByRole("heading", { name: "We will be careful" })).toBeVisible();
  await expect(page.getByText(/SPF 30 or more and a lip balm/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Please see a doctor" })).toHaveCount(0);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("button", { name: "Start from scratch" })).toBeVisible();
});
