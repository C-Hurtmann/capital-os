import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
test.use({ baseURL: "http://127.0.0.1:5178" });
const endpoint = "**/api/v1/transactions?*";
const expense = {
  bankId: "b",
  occurredAt: "2026-11-14T12:00:00Z",
  amountMinor: -100,
  operationAmountMinor: -100,
  operationCurrencyCode: 980,
  balanceMinor: 200,
  mcc: 5411,
  commissionMinor: 0,
  categoryId: "groceries",
};
const data = {
  computedAt: "2026-11-15T12:00:00Z",
  timeZone: "Europe/Kyiv",
  currency: "UAH",
  items: [expense],
  nextCursor: null,
};
test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/**", (r) => r.fulfill({ status: 503 }));
});
for (const width of [375, 390, 1440])
  test(`search control keyboard, no GET while typing and accessible layout ${width}`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    const requests: URL[] = [];
    await page.route(endpoint, (r) => {
      const url = new URL(r.request().url());
      requests.push(url);
      return r.fulfill({
        json: {
          ...data,
          items: url.searchParams.has("categoryId")
            ? [{ ...expense, categoryId: url.searchParams.get("categoryId") }]
            : [
                expense,
                { ...expense, bankId: "a", amountMinor: 100, categoryId: null },
                { ...expense, bankId: "0", amountMinor: 0, categoryId: null },
              ],
        },
      });
    });
    await page.goto("/");
    await page
      .getByRole("button", { name: "Transactions", exact: true })
      .click();
    await expect(page.locator(".tx-table tbody tr")).toHaveCount(3);
    const initialRequests = requests.length;
    await expect(page.getByLabel("Direction", { exact: true })).toHaveCount(0);
    const trigger = page.getByRole("button", { name: /^Category / });
    await trigger.click();
    const search = page.getByRole("combobox", { name: "Search categories" });
    await expect(search).toBeFocused();
    await search.fill("  GROc  ");
    await expect(page.getByRole("option")).toHaveCount(2);
    await search.press("Enter");
    expect(requests).toHaveLength(initialRequests);
    await expect(search).toBeVisible();
    await search.press("ArrowDown");
    await search.press("ArrowDown");
    await search.press("Enter");
    await expect(trigger).toHaveText("Groceries");
    await expect(trigger).toBeFocused();
    await expect(page.locator(".tx-applied")).toContainText("All categories");
    expect(requests).toHaveLength(initialRequests);
    await trigger.click();
    await expect(search).toHaveValue("");
    await expect(
      page.getByRole("option", { name: "Groceries", exact: true }),
    ).toHaveAttribute("aria-selected", "true");
    await search.fill("impossible");
    await expect(
      page.getByText("No categories match your search"),
    ).toBeVisible();
    await expect(
      page.getByRole("option", { name: "All categories" }),
    ).toBeVisible();
    await page
      .getByRole("button", { name: "Clear search", exact: true })
      .click();
    await expect(search).toBeFocused();
    await expect(search).toHaveValue("");
    await expect(trigger).toHaveText("Groceries");
    await search.fill("Professional & business");
    await expect(
      page.getByRole("option", { name: "Professional & business services" }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    expect(
      (
        await new AxeBuilder({ page })
          .include(".tx-filters")
          .withTags(["wcag2a", "wcag2aa"])
          .analyze()
      ).violations,
    ).toEqual([]);
    await page.screenshot({
      path: `test-results/category-${width}.png`,
      fullPage: true,
    });
    await search.press("Escape");
    await expect(trigger).toBeFocused();
    await expect(trigger).toHaveText("Groceries");
    await trigger.click();
    await search.fill("money");
    await search.press("Space");
    await expect(search).toHaveValue("money ");
    await page.getByRole("heading", { name: "Filters", exact: true }).click();
    await expect(search).not.toBeVisible();
    await page.getByRole("button", { name: "Apply filters" }).click();
    await expect(page.locator(".tx-applied")).toContainText("Groceries");
    expect(requests.at(-1)!.searchParams.get("categoryId")).toBe("groceries");
    expect(requests.every((u) => !u.searchParams.has("direction"))).toBe(true);
    await trigger.click();
    await search.press("Tab");
    await expect(
      page.getByRole("button", { name: "Clear search", exact: true }),
    ).toBeFocused();
    await page.keyboard.press("Tab");

    await expect(search).not.toBeVisible();
    await page.getByRole("button", { name: "Clear", exact: true }).click();
    await expect(page.locator(".tx-applied")).toContainText("All categories");
    expect(requests.at(-1)!.searchParams.has("categoryId")).toBe(false);
  });
test("sparse continuation preserves confirmed category despite draft, then 422 refresh and mismatched response", async ({
  page,
}) => {
  let bad = false;
  const urls: URL[] = [];
  await page.route(endpoint, (r) => {
    const u = new URL(r.request().url());
    urls.push(u);
    const c = u.searchParams.get("cursor");
    if (c === "last") return r.fulfill({ status: 422 });
    if (bad)
      return r.fulfill({
        json: { ...data, items: [{ ...expense, categoryId: "other" }] },
      });
    if (u.searchParams.has("categoryId"))
      return r.fulfill({
        json: {
          ...data,
          items: c === "next" ? [expense] : [],
          nextCursor: c === "next" ? "last" : c === "empty" ? "next" : "empty",
        },
      });
    return r.fulfill({ json: data });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Transactions", exact: true }).click();
  await expect(page.locator(".tx-table tbody tr")).toHaveCount(1);
  const trigger = page.getByRole("button", { name: /^Category / });
  await trigger.click();
  await page.getByRole("option", { name: "Groceries", exact: true }).click();
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(
    page.getByRole("heading", { name: "No matches in this batch" }),
  ).toBeVisible();
  await trigger.click();
  await page
    .getByRole("option", { name: "Uncategorized", exact: true })
    .click();
  await page.getByRole("button", { name: "Continue searching" }).click();
  await expect(
    page.getByRole("button", { name: "Continue searching" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Continue searching" }).click();
  await expect(page.locator(".tx-table tbody tr")).toHaveCount(1);
  expect(urls.at(-1)!.searchParams.get("categoryId")).toBe("groceries");
  await expect(trigger).toHaveText("Uncategorized");
  await page.getByRole("button", { name: "View more" }).click();
  await expect(page.getByRole("alert")).toContainText("Refresh the list");
  bad = true;
  await page.getByRole("button", { name: "Refresh list" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Invalid transactions response",
  );
  await expect(page.locator(".tx-table tbody tr")).toHaveCount(1);
  expect(urls.at(-1)!.searchParams.has("cursor")).toBe(false);
  await expect(page.locator(".tx-applied")).toContainText("Groceries");
});
