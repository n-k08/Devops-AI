import { test, expect } from "@playwright/test";
import { zipSync, strToU8 } from "fflate";

test("create, upload, explore, rename and delete a project", async ({
  page,
}) => {
  const name = `Payments ${Date.now()}`;
  await page.goto("/register");
  await page
    .getByLabel("Email address")
    .fill(`projects-${Date.now()}@example.com`);
  await page
    .getByLabel("Password", { exact: true })
    .fill("Repository-browser-password42");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByRole("heading", { name: "Workspace overview" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Projects", exact: true }).click();
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByLabel("Description").fill("Browser integration fixture");
  await page
    .getByRole("button", { name: "Create project", exact: true })
    .click();
  await page.getByRole("link", { name: new RegExp(name) }).click();
  const zipped = zipSync({
    "payment.py": strToU8("def total(value):\n    return value * 2\n"),
    "tests/test_payment.py": strToU8(
      "from payment import total\n\ndef test_total():\n    assert total(2) == 4\n",
    ),
  });
  await page.getByLabel("ZIP repository").setInputFiles({
    name: "payments.zip",
    mimeType: "application/zip",
    buffer: Buffer.from(zipped),
  });
  await expect(
    page.getByText("Repository uploaded and scanned successfully."),
  ).toBeVisible();
  await page.getByRole("button", { name: "payment.py", exact: true }).click();
  await expect(page.locator(".monaco-editor")).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".view-lines")).toContainText("def total");
  await page.getByLabel("Search files").fill("test_payment");
  await expect(
    page.getByRole("button", { name: "payment.py", exact: true }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  await page.getByLabel("Project name").fill(`${name} updated`);
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(
    page.getByRole("heading", { name: `${name} updated` }),
  ).toBeVisible();
  await page.screenshot({
    path: "../.local/repository-workspace.png",
    fullPage: true,
  });
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Delete project" }).click();
  await expect(page).toHaveURL(/\/app\/projects$/);
  await expect(page.getByRole("link", { name: new RegExp(name) })).toHaveCount(
    0,
  );
});
