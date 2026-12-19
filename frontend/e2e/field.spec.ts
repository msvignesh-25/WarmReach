import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("offline report completes a reserved, assigned and verified fulfilment lifecycle", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  await expect(page.getByText(/Offline shell ready/)).toBeVisible();
  await page.waitForFunction(() => !!navigator.serviceWorker.controller);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  const note = "DEMO DATA blanket " + randomUUID();
  await context.setOffline(true);
  await page.getByLabel("What is needed?").fill(note);
  await page.getByLabel("Quantity needed").fill("2");
  await page.getByRole("button", { name: "Save report" }).click();
  await expect(page.getByText("PENDING_SYNC")).toBeVisible();
  await page.reload();
  await expect(page.getByText(note)).toBeVisible();
  await expect(page.getByText("PENDING_SYNC")).toBeVisible();
  await context.setOffline(false);
  await expect(page.getByText("SYNCED", { exact: true })).toBeVisible();

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByRole("button", { name: "Coordinator" }).click();
  const pointForm = page.getByRole("heading", { name: "Resource points and inventory" }).locator("..")
    .locator("form").first();
  await pointForm.getByLabel("Point name").fill("E2E synthetic point");
  await pointForm.getByLabel("Designated area").fill("DEMO_AREA_01");
  await pointForm.getByLabel("Provider").fill("Synthetic E2E provider");
  await pointForm.getByRole("button", { name: "Register synthetic point" }).click();
  await expect(page.getByText("Synthetic resource point saved.")).toBeVisible();
  const addStock = page.getByRole("heading", { name: "Resource points and inventory" }).locator("..")
    .locator("form").nth(1);
  await addStock.getByLabel("Resource point").selectOption({ index: 1 });
  await addStock.getByLabel("Available quantity").fill("2");
  await addStock.getByLabel("Stock source / entry reason").fill("Synthetic E2E stock receipt");
  await addStock.getByRole("button", { name: "Add inventory" }).click();
  await expect(page.getByText(/2 available · 0 reserved/)).toBeVisible();

  const card = page.getByRole("article").filter({ hasText: note });
  await expect(card).toHaveCount(1);
  await card.getByRole("button", { name: "reviewed", exact: true }).click();
  await expect(card.getByText("reviewed · v2")).toBeVisible();
  await expect(card.getByLabel("Volunteer identity (local demo)")).toHaveValue("demo-volunteer");
  await card.getByLabel("Stock for Blanket").selectOption({ index: 1 });
  await card.getByRole("button", { name: "Reserve and assign" }).click();
  await expect(card.getByText("assigned · v3")).toBeVisible();

  await page.getByRole("button", { name: "Volunteer" }).click();
  const task = page.getByRole("article").filter({ hasText: /Request .* collection point/ });
  await expect(task.getByText("offered · v1")).toBeVisible();
  await task.getByRole("button", { name: "Accept" }).click();
  await expect(task.getByText("accepted · v2")).toBeVisible();
  await task.getByRole("button", { name: "Record collection" }).click();
  await expect(task.getByText("collected · v3")).toBeVisible();
  await task.getByRole("button", { name: "Report delivery" }).click();
  await expect(task.getByText("delivery reported · v4")).toBeVisible();

  await page.getByRole("button", { name: "Coordinator" }).click();
  const deliveryTask = page.getByRole("article").filter({ hasText: /delivery reported · v4/ });
  await deliveryTask.getByRole("button", { name: "Verify delivery" }).click();
  await expect(card.getByText("assisted · v4")).toBeVisible();
  await card.getByRole("button", { name: "closed", exact: true }).click();
  await expect(card.getByText("closed · v5")).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: "Coordinator" }).click();
  await expect(card.getByText("closed · v5")).toBeVisible();
});
test("lost acknowledgement stays queued and manual retry reuses ID", async ({
  page,
}) => {
  const ids: string[] = [];
  await page.route("**/api/v1/sync/events", async (route) => {
    ids.push(route.request().postDataJSON().event_id);
    const r = await route.fetch();
    if (ids.length === 1) {
      expect(r.status()).toBe(201);
      await route.abort();
    } else {
      expect(r.status()).toBe(200);
      expect((await r.json()).duplicate).toBe(true);
      await route.fulfill({ response: r });
    }
  });
  await page.goto("/");
  await page.getByLabel("What is needed?").fill("DEMO DATA retry check");
  await page.getByRole("button", { name: "Save report" }).click();
  await expect(page.getByText("SYNC_FAILED", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Sync now" }).click();
  await expect(page.getByText("SYNCED", { exact: true })).toBeVisible();
  expect(ids).toHaveLength(2);
  expect(ids[0]).toBe(ids[1]);
  await page.getByRole("button", { name: "Clear synced from device" }).click();
  await expect(page.getByText(/Saved reports will appear/)).toBeVisible();
});
