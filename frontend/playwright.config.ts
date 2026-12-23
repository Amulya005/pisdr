import { syntheticUrl } from "./playwright.synthetic";
import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./browser",
  workers: 1,
  timeout: 45000,
  use: {
    browserName: process.env.PISDR_BROWSER === "firefox" ? "firefox" :
      process.env.PISDR_BROWSER === "webkit" ? "webkit" : "chromium",
    channel: process.env.PISDR_BROWSER ? undefined : "msedge",
    baseURL:
      syntheticUrl(process.env.PISDR_SYNTHETIC_URL) ||
      process.env.TARGET ||
      "http://127.0.0.1:4180",
    viewport: { width: 1440, height: 1000 },
  },
});
