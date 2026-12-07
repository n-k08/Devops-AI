import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  workers: 1,
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  use: {
    baseURL: "http://localhost:5173",
    ...devices["Desktop Edge"],
    channel: "msedge",
  },
  webServer: [
    {
      command: "npm run preview -- --host localhost --port 5173",
      url: "http://localhost:5173",
      reuseExistingServer: true,
    },
    {
      command:
        process.platform === "win32"
          ? '"..\\backend\\.venv\\Scripts\\python.exe" "..\\scripts\\test_api.py"'
          : "../backend/.venv/bin/python ../scripts/test_api.py",
      url: "http://127.0.0.1:8011/api/v1/health/live",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
  reporter: "list",
});
