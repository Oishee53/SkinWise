import { expect, test } from "@playwright/test";

test("J4: under 18 is turned away, nothing is sent and nothing is stored", async ({
  page,
  context,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => requests.push(new URL(request.url()).pathname));
  await page.goto("/");
  await expect(page.getByText("How old are you?")).toBeVisible();
  requests.length = 0;

  await page.getByLabel("Under 18").check();
  await page.getByRole("button", { name: "Continue" }).click();

  await expect(
    page.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeVisible();
  await expect(page.getByText(/ask a parent or see a doctor/i)).toBeVisible();
  expect(requests.filter((path) => path.startsWith("/api/"))).toEqual([]);
  expect(await context.cookies()).toEqual([]);
  expect(await page.evaluate(() => window.localStorage.length)).toBe(0);
  expect(await page.evaluate(() => window.sessionStorage.length)).toBe(0);
});
