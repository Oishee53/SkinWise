import { expect, test, type Page } from "@playwright/test";

const PASSWORD = "a-long-test-password"; // a test value, not a real password

/** The account menu shows who is logged in. Leaves the menu open. */
async function expectLoggedInAs(page: Page, email: string): Promise<void> {
  await page.getByRole("button", { name: "Account menu" }).click();
  await expect(page.getByText(email)).toBeVisible();
}

test("register, log out, log in, then delete the account", async ({ page }) => {
  const email = `ana-${Date.now()}@example.com`;
  await page.goto("/");

  await page.getByLabel("18 to 49").check();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expectLoggedInAs(page, email);

  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByText("How old are you?")).toBeVisible();

  await page.getByRole("button", { name: "I already have an account" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("not-the-password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expectLoggedInAs(page, email);

  await page.reload();
  await expectLoggedInAs(page, email);

  await page.getByRole("button", { name: "Delete my account" }).click();
  await page.getByRole("button", { name: "Yes, delete everything" }).click();
  await expect(page.getByText("How old are you?")).toBeVisible();
});

test("the same email cannot register twice", async ({ browser }) => {
  const email = `bo-${Date.now()}@example.com`;
  for (const attempt of [1, 2]) {
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.goto("/");
    await page.getByLabel("50 or older").check();
    await page.getByRole("button", { name: "Continue" }).click();
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    if (attempt === 1) await expectLoggedInAs(page, email);
    else await expect(page.getByRole("alert")).toContainText("already");
    await context.close();
  }
});
