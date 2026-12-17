import { expect, test } from "@playwright/test";

test("flagship support journey", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/overview/);
  await page.goto("/workflows");
  await expect(page.getByText("[DEMO] Payment support")).toBeVisible();
  await page.getByText("[DEMO] Payment support").click();
  await expect(page.getByText("Publish")).toBeVisible();
  await page.getByRole("button", { name: "Run" }).click();
  await expect(page).toHaveURL(/executions/);
  await page.goto("/approvals");
  await page.waitForTimeout(1500);
  const row = page.getByText("sandbox_refund_execute");
  if (await row.count()) {
    await row.first().click();
    await page.getByRole("button", { name: "Approve" }).click();
  }
  await page.goto("/executions");
  await expect(page.locator("table")).toBeVisible();
  await page.goto("/evaluations");
  await expect(page.getByText("Evaluations")).toBeVisible();
});
