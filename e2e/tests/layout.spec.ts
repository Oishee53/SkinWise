import { expect, test, type Locator, type Page } from "@playwright/test";

import {
  answerHealthNo,
  answerWarningSignsNo,
  openProfile,
  passSafetyCheck,
  registerAndOpenSafetyForm,
  saveProfile,
} from "./helpers";

const PHONE = { width: 375, height: 812 };
const FAIL_CLOSED =
  "We cannot check safety right now. If you have swelling of the face or lips, trouble breathing or an eye injury, go to the nearest hospital emergency department now.";

test.use({ viewport: PHONE });

async function expectNoSidewaysScroll(page: Page): Promise<void> {
  const widths = await page.evaluate(() => ({
    page: document.documentElement.scrollWidth,
    window: document.documentElement.clientWidth,
  }));
  expect(widths.page).toBeLessThanOrEqual(widths.window);
}

/** The sticky top bar or the bottom bar must not lie over this text. */
async function expectNotCovered(target: Locator): Promise<void> {
  const free = await target.evaluate((element) => {
    const box = element.getBoundingClientRect();
    const x = box.left + box.width / 2;
    return [box.top + 2, box.bottom - 2].every((y) => {
      const top = document.elementFromPoint(x, y);
      return top !== null && element.contains(top);
    });
  });
  expect(free).toBe(true);
}

/** Contrast ratio (1 to 21) between an element's text and what is behind it. */
async function contrastOf(page: Page, selector: string): Promise<number> {
  return page.locator(selector).first().evaluate((element) => {
    const parse = (value: string): [number, number, number, number] => {
      const numbers = value.match(/[\d.]+/g)?.map(Number) ?? [0, 0, 0, 0];
      return [numbers[0] ?? 0, numbers[1] ?? 0, numbers[2] ?? 0, numbers[3] ?? 1];
    };
    const luminance = ([r, g, b]: number[]): number => {
      const [lr, lg, lb] = [r, g, b].map((channel) => {
        const c = (channel ?? 0) / 255;
        return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * (lr ?? 0) + 0.7152 * (lg ?? 0) + 0.0722 * (lb ?? 0);
    };
    let background: [number, number, number, number] = [255, 255, 255, 1];
    for (let node: Element | null = element; node; node = node.parentElement) {
      const color = parse(getComputedStyle(node).backgroundColor);
      if (color[3] > 0) {
        background = color;
        break;
      }
    }
    const text = parse(getComputedStyle(element).color);
    const [a, b] = [luminance(text), luminance(background)];
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  });
}

test("the emergency screen is clear and fits a phone", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "layout");
  await answerWarningSignsNo(page);
  await answerHealthNo(page);
  await page.getByRole("group", { name: /Swelling of face, lips/ }).getByLabel("Yes").check();
  await page.getByRole("button", { name: "Check my answers" }).click();

  const instruction = page.getByText(
    "Go to the nearest hospital emergency department now. Do not wait.",
  );
  await expect(page.getByRole("heading", { name: "This could be an emergency" })).toBeInViewport();
  await expect(instruction).toBeInViewport();
  await expectNotCovered(page.getByRole("heading", { name: "This could be an emergency" }));
  await expectNotCovered(instruction);
  await expectNoSidewaysScroll(page);

  const box = page.locator(".stop-box");
  await expect(box).toHaveCount(1);
  const size = await instruction.evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
  expect(size).toBeGreaterThanOrEqual(20);
  const frame = await box.evaluate((el) => {
    const style = getComputedStyle(el);
    return { border: parseFloat(style.borderTopWidth), background: style.backgroundColor };
  });
  expect(frame.border).toBeGreaterThanOrEqual(3);
  expect(frame.background).not.toBe("rgba(0, 0, 0, 0)");
  expect(await contrastOf(page, ".stop-box p")).toBeGreaterThanOrEqual(4.5);
});

test("the fail-closed text and Try again are visible on a phone when the API fails", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "layout-down");
  await answerWarningSignsNo(page);
  await answerHealthNo(page);
  await page.route("**/api/safety/assessments", (route) => route.abort());

  await page.getByRole("button", { name: "Check my answers" }).click();

  await expect(page.getByText(FAIL_CLOSED)).toBeInViewport();
  await expect(page.getByRole("button", { name: "Try again" })).toBeInViewport();
  await expectNoSidewaysScroll(page);
  await expect(page.locator(".stop-box")).toHaveCount(1);
});

test("the safety form fits a phone and is readable", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "layout-form");
  await expectNoSidewaysScroll(page);

  await answerWarningSignsNo(page);
  await answerHealthNo(page);
  await expectNoSidewaysScroll(page);
  await expect(page.locator('section[aria-label="Warning signs"] input:checked')).toHaveCount(12);

  const fontSize = await page
    .getByRole("button", { name: "Check my answers" })
    .evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
  expect(fontSize).toBeGreaterThanOrEqual(16);
  expect(await contrastOf(page, "h1")).toBeGreaterThanOrEqual(4.5);
  expect(await contrastOf(page, "form legend")).toBeGreaterThanOrEqual(4.5);
  expect(await contrastOf(page, "button[type=submit]")).toBeGreaterThanOrEqual(4.5);
});

test("the safety form shows a focus ring on the keyboard", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "layout-focus");

  await page.getByRole("button", { name: "Check my answers" }).focus();
  await page.keyboard.press("Shift"); // a keyboard event, so the browser applies :focus-visible

  const outline = await page
    .getByRole("button", { name: "Check my answers" })
    .evaluate((el) => {
      const style = getComputedStyle(el);
      return { width: parseFloat(style.outlineWidth), style: style.outlineStyle };
    });
  expect(outline.style).not.toBe("none");
  expect(outline.width).toBeGreaterThanOrEqual(2);
});

test("on a phone the pages and the reaction button stay in reach while scrolling", async ({
  page,
}) => {
  await registerAndOpenSafetyForm(page, "layout-bars");
  await page.evaluate(() => window.scrollTo(0, 1500));

  const reaction = page.getByRole("button", { name: "Having a reaction?" });
  await expect(reaction).toBeInViewport();
  await expectNotCovered(reaction);
  const nav = page.getByRole("navigation", { name: "Main" });
  const box = await nav.boundingBox();
  expect((box?.y ?? 0) + (box?.height ?? 0)).toBeCloseTo(PHONE.height, 0);
  for (const name of ["Safety check", "Ask", "My routine", "History"]) {
    const size = await nav.getByRole("button", { name }).boundingBox();
    expect(size?.height).toBeGreaterThanOrEqual(44);
  }
  expect(await contrastOf(page, "nav button[aria-current=page]")).toBeGreaterThanOrEqual(4.5);
  expect(await contrastOf(page, "nav button:not([aria-current])")).toBeGreaterThanOrEqual(4.5);
  expect(await contrastOf(page, ".reaction-button")).toBeGreaterThanOrEqual(4.5);
});

test("on a wide screen the pages are in the top bar and nothing scrolls sideways", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await registerAndOpenSafetyForm(page, "layout-wide");
  const box = await page.getByRole("navigation", { name: "Main" }).boundingBox();
  expect((box?.y ?? 999) + (box?.height ?? 0)).toBeLessThanOrEqual(100);
  await expectNoSidewaysScroll(page);
});

test("a chosen answer is easy to tap and visibly different", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "layout-answers");
  const question = page.getByRole("group", { name: /Swelling of face, lips/ });
  await question.getByLabel("No", { exact: true }).check();
  const [yes, no] = await question.locator("label").evaluateAll((labels) =>
    labels.map((label) => ({
      height: label.getBoundingClientRect().height,
      border: getComputedStyle(label).borderTopColor,
    })),
  );
  expect(yes.height).toBeGreaterThanOrEqual(44);
  expect(no.height).toBeGreaterThanOrEqual(44);
  expect(no.border).not.toBe(yes.border);
});

test("the top bar fits small phones and small laptops", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "layout-widths");
  const nav = page.getByRole("navigation", { name: "Main" });
  await expect(nav.getByRole("button")).toHaveCount(4);
  for (const width of [320, 360, 768, 864, 1024]) {
    await page.setViewportSize({ width, height: 800 });
    await expectNoSidewaysScroll(page);
    await expect(page.getByRole("button", { name: "Account menu" })).toBeInViewport({ ratio: 1 });
    // Every page name stays on one line.
    const lines = await nav.getByRole("button").evaluateAll((buttons) =>
      buttons.map((button) => {
        const text = document.createRange();
        text.selectNodeContents(button.lastChild as Node);
        return text.getClientRects().length;
      }),
    );
    expect(lines, `at ${width}px`).toEqual([1, 1, 1, 1]);
  }
});

test("profile, results, routine, reaction and history fit small phones", async ({ page }) => {
  const fits = async () => {
    for (const width of [320, 375]) {
      await page.setViewportSize({ width, height: 812 });
      await expectNoSidewaysScroll(page);
    }
  };
  await registerAndOpenSafetyForm(page, "layout-step2");
  await openProfile(page);
  await fits();
  await page.getByRole("button", { name: "Safety check" }).click();
  await saveProfile(page);
  await passSafetyCheck(page);
  await page.getByRole("button", { name: "Start from scratch" }).click();
  await expect(page.getByRole("article").first()).toBeVisible();
  await fits();

  await page.getByRole("button", { name: "Start this routine" }).click();
  await expect(page.getByText("Patch test: day 1 of 7 to 10")).toBeVisible();
  await expect(page.getByRole("progressbar", { name: "Patch test progress" })).toBeVisible();
  await fits();
  for (const status of await page.locator(".status").all()) await expect(status).toBeVisible();
  expect(await contrastOf(page, ".status.active")).toBeGreaterThanOrEqual(4.5);
  expect(await contrastOf(page, ".status:not(.active)")).toBeGreaterThanOrEqual(4.5);

  await page.getByRole("button", { name: "Having a reaction?" }).click();
  await expect(page.locator(".sign-button").first()).toBeVisible();
  await fits();
  expect(await contrastOf(page, ".sign-button")).toBeGreaterThanOrEqual(4.5);
  const sizes = await page
    .locator(".sign-button")
    .evaluateAll((buttons) => buttons.map((button) => button.getBoundingClientRect()));
  for (const size of sizes) expect(size.height).toBeGreaterThanOrEqual(44);
  expect(new Set(sizes.map((size) => Math.round(size.width))).size).toBe(1); // one tidy column

  await page.getByRole("button", { name: "History" }).click();
  await expect(page.getByRole("heading", { name: "All products" })).toBeVisible();
  await fits();
});
