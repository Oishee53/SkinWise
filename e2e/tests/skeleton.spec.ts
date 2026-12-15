import { expect, test } from "@playwright/test";

test("uses fake providers whatever .env says", async ({ request }) => {
  const response = await request.get("/api/health");

  expect(await response.json()).toMatchObject({ llm_provider: "fake", product_source: "fake" });
});

test("the home page shows ok", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByText("Status: ok")).toBeVisible();
});
