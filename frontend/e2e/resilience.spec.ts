import { test, expect } from "@playwright/test";
test("a bad receipt stays queued and no session reaches the shell cache", async ({
  page,
}) => {
  await page.route("**/api/v1/sync/events", (route) =>
    route.fulfill({
      status: 201,
      json: {
        event_id: "wrong",
        result: "ACCEPTED",
        duplicate: false,
        request_id: "other",
        version: 1,
        server_received_at: new Date().toISOString(),
      },
    }),
  );
  await page.goto("/");
  await expect(page.getByText(/Offline shell ready/)).toBeVisible();
  await page
    .getByLabel("What is needed?")
    .fill("DEMO DATA invalid acknowledgement");
  await page.getByRole("button", { name: "Save report" }).click();
  await expect(page.getByText("SYNC_FAILED", { exact: true })).toBeVisible();
  const urls = await page.evaluate(async () => {
    const requests = await Promise.all(
      (await caches.keys()).map(async (k) => (await caches.open(k)).keys()),
    );
    return requests.flat().map((r) => r.url);
  });
  expect(urls.length).toBeGreaterThan(0);
  expect(urls.some((url) => /\/api\/|demo-session/.test(url))).toBe(false);
});
test("coordinator sees a stale conflict without silently overwriting a newer status", async ({
  page,
}) => {
  const note = "DEMO DATA stale coordinator test";
  await page.goto("/");
  await page.getByLabel("What is needed?").fill(note);
  await page.getByRole("button", { name: "Save report" }).click();
  await expect(page.getByText("SYNCED", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Coordinator" }).click();
  const card = page.getByRole("article").filter({ hasText: note });
  await page.route("**/status", async (route) => {
    const first = await route.fetch({
      postData: { expected_version: 1, status: "REVIEWED" },
    });
    expect(first.status()).toBe(200);
    await route.continue();
  });
  await card.getByRole("button", { name: "reviewed" }).click();
  await expect(page.getByText(/Conflict. Refresh/)).toBeVisible();
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(card.getByText("reviewed · v2")).toBeVisible();
});
