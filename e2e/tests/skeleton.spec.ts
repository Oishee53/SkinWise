import { expect, test } from "@playwright/test";

test("uses fake providers whatever .env says", async ({ request }) => {
  const response = await request.get("/api/health");

  expect(await response.json()).toMatchObject({ llm_provider: "fake", product_source: "fake" });
});

test("the home page opens and shows no technical text", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByText("How old are you?")).toBeVisible();
  await expect(page.getByText(/schema version|Status:/)).toHaveCount(0);
  await expect(page.getByRole("alert")).toHaveCount(0);
});
