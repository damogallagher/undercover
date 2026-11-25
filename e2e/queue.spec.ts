import { expect, test } from "@playwright/test";

test("the queue shows every claim in order", async ({ page }) => {
  await page.goto("/");
  const rows = page.locator("tbody tr");
  await expect(rows).toHaveCount(25);
  await expect(rows.first()).toContainText("CLM-1001");
  await expect(rows.first()).toContainText("$420.00");
  await expect(rows.last()).toContainText("CLM-1025");
});

test("the instructions are read only", async ({ page }) => {
  await page.goto("/#/instructions");
  await expect(page.getByText("You are the UnderCover Agent")).toBeVisible();
  await expect(page.getByRole("textbox")).toHaveCount(0);
});
