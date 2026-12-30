import { expect, test, type Page } from "@playwright/test";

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

test("when the AI is down, results still come, by our knowledge base, with a banner", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ai-down");
  await saveProfile(page);
  await passSafetyCheck(page);
  await setAiDown(page, true);
  try {
    await page.getByRole("button", { name: "I have a routine" }).click();
    await page.getByRole("button", { name: "Find a sunscreen" }).click();
    await expect(page.getByText(/ordered by our ingredient knowledge base/)).toBeVisible();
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

// "Ask SkinWise" (feature 26). In this file because "AI down" is one switch for the whole server,
// and the tests of one file run one after another.

async function ask(page: Page, question: string): Promise<void> {
  await page.getByLabel("Your question").fill(question);
  await page.getByRole("button", { name: "Send" }).click();
}

async function expectNoSidewaysScroll(page: Page): Promise<void> {
  const extra = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(extra).toBeLessThanOrEqual(0);
}

test("before the safety check the agent does not answer", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ask-gate");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await ask(page, "Find a cleanser");
  await page.getByRole("button", { name: "Answer the safety questions" }).click();
  await expect(page.getByRole("button", { name: "Check my answers" })).toBeVisible();
});

test("a warning word opens the safety question", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ask-warning");
  await saveProfile(page);
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await ask(page, "my lips feel swollen after the new cream");
  await expect(page.getByRole("heading", { name: "One safety question first" })).toBeVisible();
  await page.getByRole("button", { name: "Yes, I have one of these" }).click();
  await expect(
    page.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeVisible();
});

test("ask, see the steps and the cards, choose: phone and desktop", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ask");
  await saveProfile(page);
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await ask(page, "Find a cleanser under 2000 taka");

  const steps = page.getByRole("list", { name: "What I did" });
  await expect(steps.getByRole("listitem").first()).toBeVisible();
  await expect(steps.getByText(/Concern agent/)).toBeVisible();
  await expect(page.getByRole("article").first()).toBeVisible();
  const box = page.getByLabel("Your question");
  const nav = page.getByRole("navigation", { name: "Main" });
  for (const [width, height] of [
    [320, 640],
    [375, 812],
    [1280, 800],
  ]) {
    await page.setViewportSize({ width, height });
    await expectNoSidewaysScroll(page);
    await page.evaluate(() => window.scrollTo(0, 0));
    await expect(box).toBeInViewport({ ratio: 1 }); // always in reach, also above the cards
    if (width < 864) {
      const [form, bar] = [await box.boundingBox(), await nav.boundingBox()];
      expect((form?.y ?? 0) + (form?.height ?? 0)).toBeLessThanOrEqual(bar?.y ?? 0);
    }
    // A button reached with the keyboard is never under the question box.
    const choose = page.getByRole("button", { name: "Choose and start the patch test" }).first();
    await choose.scrollIntoViewIfNeeded();
    await choose.focus();
    const [button, form] = [await choose.boundingBox(), await box.boundingBox()];
    expect((button?.y ?? 0) + (button?.height ?? 0)).toBeLessThanOrEqual(form?.y ?? 0);
  }

  await page.getByRole("button", { name: "Choose and start the patch test" }).first().click();
  await expect(page.getByText("Patch test: day 1 of 7 to 10")).toBeVisible();
});

test("a chat is saved: reload, go on asking, open it again, delete it", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ask-saved");
  await saveProfile(page);
  await passSafetyCheck(page);
  const openAsk = () => page.getByRole("button", { name: "Ask", exact: true }).click();
  await openAsk();
  await ask(page, "Find a cleanser under 2000 taka");
  await expect(page.getByRole("article").first()).toBeVisible();
  const products = await page.getByRole("article").count();

  await page.reload();
  await openAsk();
  await expect(page.getByRole("article")).toHaveCount(products);
  await ask(page, "Find a sunscreen");
  await expect(page.getByText("Find a sunscreen", { exact: true })).toBeVisible();
  await expect(page.getByRole("list", { name: "What I did" })).toHaveCount(2);

  await page.getByRole("button", { name: "New chat" }).click();
  await expect(page.getByRole("article")).toHaveCount(0);
  await page.getByText("Your chats (1)").click();
  for (const width of [320, 1280]) {
    await page.setViewportSize({ width, height: 800 });
    await expectNoSidewaysScroll(page);
  }
  await page.getByRole("button", { name: /^Find a cleanser under 2000 taka \d/ }).click();
  await expect(page.getByRole("list", { name: "What I did" })).toHaveCount(2);

  // A new safety check: the products in the old chat can no longer be chosen.
  await expect(page.getByRole("button", { name: /Choose and start/ }).first()).toBeVisible();
  await page.getByRole("button", { name: "Safety check" }).click();
  await passSafetyCheck(page);
  await openAsk();
  await expect(page.getByRole("button", { name: "Search again" }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: /Choose and start/ })).toHaveCount(0);

  await page.getByText("Your chats (1)").click();
  await page.getByRole("button", { name: /^Delete the chat/ }).click();
  await page.getByRole("button", { name: "Yes, delete this chat" }).click();
  await expect(page.getByText("Your chats (0)")).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(0);
});

test("when the AI is down a simple question still gets products, another the normal search", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "ask-down");
  await saveProfile(page);
  await passSafetyCheck(page);
  await setAiDown(page, true);
  try {
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    await ask(page, "suggest a serum for dark spots");
    await expect(page.getByText(/The main AI cannot answer now/)).toBeVisible();
    await expect(page.getByRole("list", { name: "Why it fits you" }).first()).toBeVisible();
    await ask(page, "Which of these would my sister like?");
    await page.getByRole("button", { name: "Go to the product search" }).click();
    await expect(page.getByRole("button", { name: "Find a cleanser" })).toBeVisible();
  } finally {
    await setAiDown(page, false);
  }
});
