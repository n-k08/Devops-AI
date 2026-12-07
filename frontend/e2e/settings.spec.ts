import { test, expect } from "@playwright/test";

test("provider settings save securely and missing credentials are explained", async ({
  page,
}) => {
  await page.route("http://localhost:8000/api/v1/**", (route) =>
    route.continue({
      url: route.request().url().replace("localhost:8000", "127.0.0.1:8011"),
    }),
  );
  await page.goto("/register");
  await page
    .getByLabel("Email address")
    .fill(`settings-${Date.now()}@example.com`);
  await page
    .getByLabel("Password", { exact: true })
    .fill("Settings-browser-password42");
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Workspace overview" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await page.getByLabel("Model ID").fill("test-model");
  await page
    .getByLabel("API key", { exact: true })
    .fill("test-only-never-a-real-provider-key");
  await page
    .getByRole("button", { name: "Save settings", exact: true })
    .click();
  await expect(
    page.getByText("Settings saved. The key field has been cleared.", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(page.getByLabel("API key", { exact: true })).toHaveValue("");
  expect(
    await page.evaluate(() => Object.values(localStorage).join("")),
  ).not.toContain("test-only-never-a-real-provider-key");
  await page.getByLabel("Remove the saved key").check();
  await page
    .getByRole("button", { name: "Save settings", exact: true })
    .click();
  await expect(page.getByLabel("API key", { exact: true })).toHaveAttribute(
    "placeholder",
    "Enter your provider API key",
  );
  await page
    .getByRole("button", { name: "Test saved connection", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText(
    "Configure a provider model and API key in Settings",
  );
});
