import { defineConfig, devices } from "@playwright/test";

// CI only: the API and preview server must use disposable loopback resources.
if(process.env.GITHUB_ACTIONS !== "true" || process.env.ZTF_E2E_ISOLATED !== "1" || process.env.DATABASE_URL !== "postgresql+psycopg://postgres:finance_ci_only@127.0.0.1:5432/finance_ci") {
  throw new Error("Browser acceptance tests require the dedicated CI runner database.");
}
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 90000,
  expect: { timeout: 15000 },
  reporter: "list",
  use: { baseURL: "http://127.0.0.1:5173", trace: "off", screenshot: "off", video: "off" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "npm run preview -- --host 127.0.0.1 --port 5173 --strictPort",
    url: "http://127.0.0.1:5173",
    reuseExistingServer: false,
    timeout: 30000,
  },
});
