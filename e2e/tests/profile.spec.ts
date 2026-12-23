import { expect, test } from "@playwright/test";

import { openProfile, passSafetyCheck, registerAndOpenSafetyForm } from "./helpers";

test("register, fill in the profile, reload: the values are still there", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "profile");
  await openProfile(page);
  const profile = page.locator("section", {
    has: page.getByRole("heading", { name: "Your skin profile" }),
  });

  await profile.getByLabel("Top goal").selectOption("dryness");
  await profile.getByLabel("Most you will pay for one product (BDT)").fill("900");
  await profile.getByRole("group", { name: "Skin type" }).getByLabel("Dry").check();
  await profile.getByRole("group", { name: "Weather now" }).getByLabel("Hot and humid").check();
  await profile.getByLabel("Oiliness", { exact: true }).check();
  await profile.getByLabel("Lanolin", { exact: true }).check();
  await profile.getByLabel("Add another ingredient to avoid").fill("Mystery Oil");
  await profile.getByRole("button", { name: "Add" }).click();
  await profile.getByRole("button", { name: "Save profile" }).click();

  await expect(profile.getByText(/profile version 1/i)).toBeVisible();
  await expect(profile.getByText(/not recognised/i)).toContainText("Mystery Oil");

  await page.reload();
  await openProfile(page);

  const again = page.locator("section", {
    has: page.getByRole("heading", { name: "Your skin profile" }),
  });
  await expect(again.getByLabel("Top goal")).toHaveValue("dryness");
  await expect(again.getByLabel("Most you will pay for one product (BDT)")).toHaveValue("900");
  await expect(again.getByRole("group", { name: "Skin type" }).getByLabel("Dry")).toBeChecked();
  await expect(
    again.getByRole("group", { name: "Weather now" }).getByLabel("Hot and humid"),
  ).toBeChecked();
  await expect(again.getByLabel("Oiliness", { exact: true })).toBeChecked();
  await expect(again.getByLabel("Lanolin", { exact: true })).toBeChecked();
  await expect(again.getByText("Mystery Oil")).toBeVisible();
  await expect(again.getByText(/profile version 1/i)).toBeVisible();
});

test("saving without the required answers shows what is missing", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "profile-missing");
  await openProfile(page);

  await page.getByRole("button", { name: "Save profile" }).click();

  await expect(page.getByRole("alert").filter({ hasText: /top goal/i })).toBeVisible();
});

test("a new user is led to the profile, and from there back to the search", async ({ page }) => {
  await registerAndOpenSafetyForm(page, "profile-first");
  await passSafetyCheck(page);
  await expect(page.getByRole("button", { name: "Open my skin profile" })).toBeVisible();

  await page.getByRole("button", { name: "Start from scratch" }).click();
  await page.getByRole("button", { name: "Open my skin profile" }).click();
  await page.getByLabel("Top goal").selectOption("breakouts");
  await page.getByLabel("Most you will pay for one product (BDT)").fill("2500");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText(/profile version 1/i)).toBeVisible();

  await page.getByRole("button", { name: "Back to my search" }).click();
  await expect(page.getByRole("button", { name: "Start this routine" })).toBeVisible();
});
