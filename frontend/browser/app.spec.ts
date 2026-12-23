import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("overview and all research sections", async ({ page }) => {
  const start = Date.now();
  await page.goto("/");
  await expect(page.getByText("11.96", { exact: true })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  console.log("overview ms", Date.now() - start);
  await page.screenshot({
    path: "test-results/smoke/overview.png",
    fullPage: true,
  });
  await page.getByText("Export", { exact: true }).click();
  for (const type of ["JSON", "CSV"]) {
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: type, exact: true }).click();
    expect((await download).suggestedFilename()).toContain(type.toLowerCase());
  }
  await page.getByRole("button", { name: "Policy comparison" }).click();
  await page.getByLabel("Research multiplier").selectOption("0.5");
  await expect(page.getByText("-2,859.6")).toBeVisible();
  await page.getByRole("button", { name: "Research & validation" }).click();
  await expect(page.getByText("Independent Olist comparison")).toBeVisible();
});
test("live stress and guided examples", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Open simulator" }).click();
  await page.getByLabel("Scenario", { exact: true }).selectOption("4");
  await expect(page.getByText("-42", { exact: true }).first()).toBeVisible();
  await page.getByLabel("Replan with stressed success").check();
  await expect(page.getByText("-42", { exact: true })).toHaveCount(0);
  await expect(page.locator(".metrics")).toBeVisible();
  await page.getByRole("button", { name: "Guided demo" }).click();
  for (let i = 0; i < 7; i++) {
    if (i === 4) {
      await expect(page.getByText(/Toggle .*Replan/)).toBeVisible();
      await expect(
        page.getByLabel("Replan with stressed success"),
      ).toBeVisible();
    }
    await page.getByRole("button", { name: "Next scenario" }).click();
  }
  await expect(page.getByText(/Step 8/)).toBeVisible();
  await page.getByRole("button", { name: "Finish" }).click();
  await page.getByLabel("Scenario", { exact: true }).selectOption("3");
  await expect(page.getByText("-15.02", { exact: true })).toBeVisible();
  await page.screenshot({ path: "test-results/smoke/simulator.png" });
  await page.getByRole("button", { name: "Break-even analysis" }).click();
  await expect(page.getByText(/Withholding/)).toBeVisible();
  await page.getByRole("button", { name: "Recovery planner" }).click();
  await page.getByRole("slider", { name: "Available slots" }).press("Home");
  await expect(page.getByText("0 / 0", { exact: true }).first()).toBeVisible();
  await page.getByLabel("Filter actions").selectOption("Premium");
  await expect(page.getByText(/No matching/)).toBeVisible();
});
test("model inference, invalid upload and valid CSV", async ({ page }) => {
  await page.goto("/");
  if (process.env.PISDR_SYNTHETIC_URL) {
    const health = await page.request.get("/api/health");
    expect((await health.json()).model_name).toBe("synthetic-smoke-test");
  }
  await page.getByRole("button", { name: "Shipment intelligence" }).click();
  await page.getByText("Individual shipment prediction").click();
  await page.getByRole("button", { name: "Predict shipment" }).click();
  await expect(page.getByText("Shipment queue · 1")).toBeVisible();
  await expect(
    page.getByRole("cell", { name: /confident|uncertain|empty/ }),
  ).toBeVisible();
  const file = page.locator("input[type=file]");
  await file.setInputFiles({
    name: "bad.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("id\ninvalid"),
  });
  await expect(page.getByRole("alert")).toBeVisible();
  await file.setInputFiles("public/template.csv");
  await expect(page.getByRole("alert")).toHaveCount(0);
  await expect(page.getByText("Shipment queue · 1")).toBeVisible();
  await page.getByLabel("Sort shipments").selectOption("remaining");
});
test("keyboard and mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByText("Skip navigation").waitFor({ state: "attached" });
  await page.keyboard.press("Tab");
  await expect(page.getByText("Skip navigation")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: "test-results/smoke/mobile.png",
    fullPage: true,
  });
  for (const title of [
    "Executive overview",
    "Shipment intelligence",
    "Recovery planner",
    "What-if simulator",
    "Break-even analysis",
    "Policy comparison",
    "Research & validation",
  ]) {
    await page.getByRole("button", { name: "Open navigation" }).click();
    await page.getByRole("button", { name: title }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      title,
    ).toBeLessThanOrEqual(390);
  }
});
test("axe WCAG A and AA", async ({ page }) => {
  await page.goto("/");
  const problems = [];
  for (const title of [
    "Executive overview",
    "Shipment intelligence",
    "Recovery planner",
    "What-if simulator",
    "Break-even analysis",
    "Policy comparison",
    "Research & validation",
  ]) {
    await page.getByRole("button", { name: title }).click();
    const scan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    for (const v of scan.violations)
      problems.push([
        title,
        v.id,
        v.nodes[0].target,
        v.nodes[0].failureSummary,
      ]);
  }
  expect(problems).toEqual([]);
});
test("Pages at /pisdr/ serves all eight guided examples without a backend", async ({
  page,
}) => {
  const { createServer } = await import("node:http");
  const { readFile } = await import("node:fs/promises");
  const { extname } = await import("node:path");
  const mime: Record<string, string> = {
    ".html": "text/html",
    ".txt": "text/plain",
    ".js": "text/javascript",
    ".json": "application/json",
    ".css": "text/css",
    ".woff2": "font/woff2",
    ".csv": "text/csv",
  };
  const server = createServer(async (req, res) => {
    const path = new URL(req.url || "/", "http://localhost").pathname;
    const file =
      path === "/pisdr/" ? "index.html" : path.slice("/pisdr/".length);
    if (
      !path.startsWith("/pisdr/") ||
      !/^([a-zA-Z0-9_-]+\/)*[a-zA-Z0-9_-]+\.[a-z0-9]+$/.test(file)
    ) {
      res.writeHead(404).end();
      return;
    }
    try {
      const body = await readFile("dist/" + file);
      res
        .writeHead(200, {
          "Content-Type": mime[extname(file)] || "application/octet-stream",
        })
        .end(body);
    } catch {
      res.writeHead(404).end();
    }
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const addr = server.address();
    if (!addr || typeof addr === "string") throw Error("Missing port");
    const base = "http://127.0.0.1:" + addr.port + "/pisdr/";
    const unexpected: string[] = [];
    await page.route("**/*", (route) => {
      const url = route.request().url();
      if (!url.startsWith(base) || url.includes("/api/")) {
        unexpected.push(url);
        return route.abort();
      }
      return route.continue();
    });
    page.on("response", (r) => {
      if (!r.ok()) unexpected.push(r.url());
    });
    await page.goto(base);
    await expect(page.getByText("Static demo")).toBeVisible();
    await page.getByRole("link", { name: "Third-party notices" }).click();
    await expect(page).toHaveURL(base + "THIRD_PARTY_NOTICES.txt");
    await expect(page.locator("body")).toContainText(
      "The Inter Project Authors",
    );
    await page.goBack();
    await expect(page.getByText("Static demo")).toBeVisible();
    await page.getByRole("button", { name: "Guided demo" }).click();
    const names = [
      "Normal operations",
      "Limited budget",
      "Severe shipment delays",
      "Reduced effectiveness",
      "Premium carrier outage",
      "Capacity shortage",
      "Expiring windows",
      "Excessive conservatism",
    ];
    for (const [i, name] of names.entries()) {
      const step = page.getByText("Step " + (i + 1) + " / 8", { exact: false });
      await expect(step).toBeVisible();
      await expect(
        page.getByLabel("Scenario", { exact: true }).locator("option:checked"),
      ).toHaveText(name);
      await expect(step).not.toContainText(
        /replan|turn on|toggle|switch|slider|adjust|enable|select a|click/i,
      );
      await expect(page.getByRole("slider")).toHaveCount(0);
      await expect(page.getByRole("checkbox")).toHaveCount(0);
      if (i === 4) {
        await expect(step).toContainText("incur fees and save no days");
        await expect(page.locator(".metric strong").first()).toHaveText("-42");
      }
      await page
        .getByRole("button", { name: i === 7 ? "Finish" : "Next scenario" })
        .click();
    }
    for (const link of await page.locator("nav button").all()) {
      await link.click();
      await expect(page.locator("h1")).toHaveText(await link.innerText());
    }
    await page.getByRole("button", { name: "Shipment intelligence" }).click();
    await expect(page.getByText(/Prediction unavailable/)).toBeVisible();
    await page.waitForLoadState("networkidle");
    expect(unexpected).toEqual([]);
  } finally {
    server.closeAllConnections();
    server.close();
  }
});
test("failure message and retry", async ({ page }) => {
  await page.route(
    "**/api/simulate",
    (route) =>
      route.fulfill({
        status: 503,
        json: { detail: "Service temporarily unavailable" },
      }),
    { times: 1 },
  );
  await page.goto("/");
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.locator(".metrics strong").first()).toHaveText("11.96");
});

test("tablet with reduced motion and enlarged planner text", async ({page})=>{
  await page.setViewportSize({width:820,height:1100});
  await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto("/");
  const open=page.getByRole("button",{name:"Open navigation"});
  await expect(page.getByText("11.96",{exact:true})).toBeVisible();
  if(await open.isVisible()) await open.click();
  await page.getByRole("button",{name:"Recovery planner"}).click();
  await page.addStyleTag({content:"html {font-size:200%} body {font-size: 2rem}"});
  await page.getByLabel("Timeline policy").selectOption("margin");
  await expect(page.getByText(/Day total · 16.99/)).toBeVisible();
  const resources = page.getByRole("region",{name:"Resources after each batch"});
  await resources.focus();
  expect(await resources.evaluate(el => {
    const header = el.querySelector("thead")!;
    return header.offsetHeight > 1 || Array.from(el.querySelectorAll("td")).every(cell =>
      !!cell.dataset.label && getComputedStyle(cell,"::before").content.includes(cell.dataset.label));
  })).toBe(true);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(820);
});
