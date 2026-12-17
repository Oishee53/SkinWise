import { expect, test, type Page } from "@playwright/test";

import { answerHealthNo, answerWarningSignsNo, registerAndOpenSafetyForm } from "./helpers";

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
  expect(await contrastOf(page, "main h1")).toBeGreaterThanOrEqual(4.5);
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
