import { defineConfig } from "@playwright/test";
const url = "http://127.0.0.1:8766";
export default defineConfig({
  workers: 1,
  timeout: 60000,
  expect: { timeout: 10000 },
  use: {
    baseURL: url,
    launchOptions: { executablePath: process.env.CHROME_BIN },
  },
});
