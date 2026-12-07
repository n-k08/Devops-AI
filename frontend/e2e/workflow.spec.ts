import { test, expect } from "@playwright/test";

test("inspect real repair evidence, approve, export, and roll back", async ({
  page,
  request,
}) => {
  test.setTimeout(180_000);
  const prepared = await request.post(
    "http://127.0.0.1:8011/__test__/fixture",
    { timeout: 120_000 },
  );
  expect(prepared.ok()).toBeTruthy();
  const fixture = await prepared.json();
  // Real HTTP API against the isolated test DB; no response mocking.
  await page.route("http://localhost:8000/api/v1/**", (route) =>
    route.continue({
      url: route.request().url().replace("localhost:8000", "127.0.0.1:8011"),
    }),
  );
  await page.goto("/login");
  await page.getByLabel("Email address").fill(fixture.email);
  await page.getByLabel("Password", { exact: true }).fill(fixture.password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Workspace overview" }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Engineering tasks", exact: true })
    .click();
  await page.getByRole("link", { name: /Test fixture: return zero/ }).click();
  await expect(
    page.getByText("Development fixture mode:", { exact: false }),
  ).toBeVisible();
  await expect(page.locator(".react-flow")).toBeVisible();
  await expect(page.locator(".react-flow__node")).toHaveCount(8);
  await page.screenshot({
    path: "../.local/agent-workflow.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Findings", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Root cause", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Testing", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Testing centre", exact: true }),
  ).toBeVisible();
  await page.locator(".test-run summary").first().click();
  await expect(
    page.getByText("Failed: 1", { exact: true }).first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "Verification", exact: true }).click();
  await expect(
    page.getByText(
      `${fixture.verification.earned_points} / ${fixture.verification.available_weight} available points`,
      { exact: true },
    ),
  ).toBeVisible();
  await page.getByRole("button", { name: "Changes", exact: true }).click();
  await expect(page.locator(".monaco-diff-editor")).toBeVisible();
  await page.screenshot({
    path: "../.local/repair-workspace.png",
    fullPage: true,
  });
  page.once("dialog", (dialog) => dialog.accept());
  await page
    .getByRole("button", { name: "Approve patch", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Roll back applied patch", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Report", exact: true }).click();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download JSON report" }).click(),
  ]);
  expect(download.suggestedFilename()).toContain(".json");
  await page.getByRole("button", { name: "Changes", exact: true }).click();
  page.once("dialog", (dialog) => dialog.accept());
  await page
    .getByRole("button", { name: "Roll back applied patch", exact: true })
    .click();
  await expect(page.getByText("rolled_back", { exact: true })).toBeVisible();
});
