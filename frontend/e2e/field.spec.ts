import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("mobile offline reload, reconnect, resource match and full coordinator lifecycle", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  await expect(page.getByText(/Offline shell ready/)).toBeVisible();
  await page.waitForFunction(() => !!navigator.serviceWorker.controller);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  const note = "DEMO DATA blanket " + randomUUID();
  await context.setOffline(true);
  await page.getByLabel("What is needed?").fill(note);
  await page.getByRole("button", { name: "Save report" }).click();
  await expect(page.getByText("PENDING_SYNC")).toBeVisible();
  await page.reload();
  await expect(page.getByText(note)).toBeVisible();
  await expect(page.getByText("PENDING_SYNC")).toBeVisible();
  await context.setOffline(false);
  await expect(page.getByText("SYNCED", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByRole("button", { name: "Coordinator" }).click();
  const card = page.getByRole("article").filter({ hasText: note });
  await expect(card).toHaveCount(1);
  await expect(card.getByText(/Demo blanket stock/)).toBeVisible();
  for (const [i, state] of [
    "reviewed",
    "assigned",
    "assisted",
    "closed",
  ].entries()) {
    await card.getByRole("button", { name: state, exact: true }).click();
    await expect(card.getByText(state + " · v" + (i + 2))).toBeVisible();
  }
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
