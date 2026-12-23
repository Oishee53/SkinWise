import { expect, test } from "@playwright/test";

import {
  ageData,
  passSafetyCheck,
  registerAndOpenSafetyForm,
  saveProfile,
  setAiDown,
} from "./helpers";

// Features B to D in the browser, on the labelled sample catalogue and the fake AI.

test("a routine from scratch: plan, patch test, start using, then an emergency reaction", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "scratch");
  await saveProfile(page);
  await passSafetyCheck(page);

  await page.getByRole("button", { name: "Start from scratch" }).click();
  await expect(page.getByRole("heading", { name: "A routine from scratch" })).toBeVisible();
  await expect(page.getByText(/sample data for testing/).first()).toBeVisible();
  await expect(page.getByText(/Patch test first/).first()).toBeVisible();
  await page.getByRole("button", { name: "Start this routine" }).click();

  await expect(page.getByRole("heading", { name: "My routine" })).toBeVisible();
  await expect(page.getByText("Patch test: day 1 of 7 to 10")).toBeVisible();
  await expect(page.getByRole("button", { name: "Start using" })).toHaveCount(0);

  // A week later (test tool), with a fresh safety check.
  await ageData(page, 7);
  await page.reload();
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "I have a routine" }).click();
  await page.getByRole("button", { name: "Start using" }).click();
  await expect(page.getByText(/You started using/)).toBeVisible();

  await page.getByRole("button", { name: "Having a reaction?" }).click();
  await page
    .getByRole("button", { name: "Swelling of the face, lips, mouth, tongue or throat" })
    .click();
  await expect(
    page.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeVisible();

  // No product was tapped, so the app asks which one it was and stops it.
  await page.getByLabel("Which product was it?").selectOption({ index: 1 });
  await page.getByRole("button", { name: "Stop this product" }).click();
  await expect(page.getByText(/^We stopped .+ and will not suggest it again\.$/)).toBeVisible();

  // The gate is closed and the safety form now asks about the reaction too.
  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "Safety check" }).click();
  await expect(page.getByText(/Since using a product/)).toBeVisible();

  await page.getByRole("button", { name: "History" }).click();
  await expect(page.getByText(/A warning sign after using it/)).toBeVisible();
});

test("my own routine: a typed product with a clashing list is flagged", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "own");
  await saveProfile(page);
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "I have a routine" }).click();

  for (const [name, list] of [
    ["My retinol cream", "Water, Retinol, Glycerin, Squalane, Panthenol"],
    ["My acid toner", "Water, Glycolic Acid, Glycerin, Butylene Glycol, Panthenol"],
  ]) {
    await page.getByRole("button", { name: "Add a product" }).click();
    await page.getByLabel("Kind of product").selectOption("TARGETED");
    await page.getByLabel("When do you use it?").selectOption("EVENING");
    await page.getByLabel("Name", { exact: true }).fill(name);
    await page.getByLabel(/Ingredients, copied from the label/).fill(list);
    await page.getByRole("button", { name: "Add to my routine" }).click();
    await expect(page.getByText("Added.")).toBeVisible();
  }

  await expect(page.getByText(/Do not use these together|Check this/).first()).toBeVisible();
  await expect(page.getByText(/retinoid/i).first()).toBeVisible();
});

test("when the AI is down, results still come, in price order, with a banner", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ai-down");
  await saveProfile(page);
  await passSafetyCheck(page);
  await setAiDown(page, true);
  try {
    await page.getByRole("button", { name: "I have a routine" }).click();
    await page.getByRole("button", { name: "Find a sunscreen" }).click();
    await expect(page.getByText(/ordered by price/)).toBeVisible();
    await expect(page.getByRole("article").first()).toBeVisible();
  } finally {
    await setAiDown(page, false);
  }
});

test("a typed reaction with a warning word asks the safety question first", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "typed");
  await page.getByRole("button", { name: "Having a reaction?" }).click();
  await page.getByLabel(/In your own words/).fill("my lips feel swollen after the new cream");
  await page.getByRole("button", { name: "Send" }).click();

  await expect(page.getByRole("heading", { name: "One safety question first" })).toBeVisible();
  await page.getByRole("button", { name: "Yes, I have one of these" }).click();
  await expect(
    page.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeVisible();
});

test("a waiting safety question can be answered after logging in again", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "waiting");
  await page.getByRole("button", { name: "Having a reaction?" }).click();
  await page.getByLabel(/In your own words/).fill("my lips feel swollen after the new cream");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("heading", { name: "One safety question first" })).toBeVisible();

  await page.reload();
  await page.getByRole("button", { name: "Answer the safety question" }).click();
  await page.getByRole("button", { name: "Yes, I have one of these" }).click();
  await expect(
    page.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeVisible();
  // No product was named, so the screen does not claim that one was stopped.
  await expect(page.getByText(/^We stopped/)).toHaveCount(0);
});

test("the full loop: choose, patch test, start, check in, stop, find another", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "loop");
  await saveProfile(page);
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "I have a routine" }).click();
  await page.getByRole("button", { name: "Find a cleanser" }).click();
  const first = page.getByRole("article").first();
  const stoppedName = (await first.getAttribute("aria-label")) ?? "";
  expect(stoppedName).not.toBe("");
  await first.getByRole("button", { name: "Choose and start the patch test" }).click();
  await expect(page.getByText("Patch test: day 1 of 7 to 10")).toBeVisible();

  await ageData(page, 7);
  await page.reload();
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "I have a routine" }).click();
  await page.getByRole("button", { name: "Start using" }).click();
  await expect(page.getByText(/You started using/)).toBeVisible();

  await ageData(page, 10);
  await page.reload();
  await page.getByRole("button", { name: "Answer now" }).click();
  await page.getByRole("button", { name: "None of these" }).click();
  await page.getByRole("button", { name: "I stopped using it" }).click();
  await page.getByRole("button", { name: "Find another product" }).click();

  // The old answers are too old: the safety check comes first, then the way back to the search.
  await page.getByRole("button", { name: "Answer the safety questions" }).click();
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "Back to my search" }).click();
  await expect(page.getByRole("article").first()).toBeVisible();
  await expect(page.getByRole("article", { name: stoppedName, exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Choose and start the patch test" }).first().click();
  await expect(page.getByText("Patch test: day 1 of 7 to 10")).toBeVisible();
});
