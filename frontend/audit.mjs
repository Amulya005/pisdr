import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import assert from "node:assert/strict";
const root = process.env.AUDIT_DIR || "../docs/audit";
function assertSnapshot(actual, expected) {
  if (typeof expected === "number" && !Number.isInteger(expected)) {
    assert.equal(typeof actual, "number");
    assert(Math.abs(actual - expected) <= 1e-12);
  } else if (expected && typeof expected === "object") {
    assert.equal(Array.isArray(actual), Array.isArray(expected));
    assert.deepEqual(Object.keys(actual).sort(), Object.keys(expected).sort());
    for (const k of Object.keys(expected))
      assertSnapshot(actual[k], expected[k]);
  } else assert.equal(actual, expected);
}
const browser = await chromium.launch({ channel: "msedge" });
const demo = JSON.parse(
  (await fs.readFile("public/demo.json", "utf8")).replace(/^\uFEFF/, ""),
);
const pages = [
  "overview",
  "shipments",
  "planner",
  "simulator",
  "break-even",
  "comparison",
  "research",
];
const outputs = [],
  issues = [];
const fmt = (n) => n.toLocaleString("en-US", { maximumFractionDigits: 2 });
const base = process.env.TARGET || "http://127.0.0.1:4180";
async function shot(page, group, name) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    window.scrollTo(0, 0);
  });
  const file = group + "/" + name + ".png";
  const info = await page.evaluate(() => ({
    width: document.documentElement.scrollWidth,
    height: document.documentElement.scrollHeight,
    clipped: [
      ...document.querySelectorAll(
        "h1,h2,label,button,summary,.metric,.panel,select,small,p",
      ),
    ]
      .filter((e) => e.clientWidth && e.scrollWidth > e.clientWidth + 1)
      .map((e) => e.innerText.slice(0, 44)),
    tables: [...document.querySelectorAll(".scroll")].map((e) => [
      e.scrollWidth,
      e.clientWidth,
    ]),
  }));
  if (info.clipped.length || info.width > page.viewportSize().width)
    issues.push([file, info]);
  await page.screenshot({ path: root + "/" + file, fullPage: true });
  outputs.push({ file, ...info });
}
try {
  for (const [group, width, height] of [
    ["desktop", 1440, 900],
    ["laptop", 1366, 768],
    ["mobile", 390, 844],
  ]) {
    const page = await browser.newPage({ viewport: { width, height } });
    page.on("pageerror", (e) => issues.push(String(e)));
    await page.goto(base, { waitUntil: "networkidle" });
    async function nav(i) {
      if (width < 800) await page.getByLabel("Open navigation").click();
      await page.locator("nav button").nth(i).click();
      await page.waitForTimeout(80);
    }
    for (let i = 0; i < pages.length; i++) {
      await nav(i);
      await shot(page, group, pages[i]);
    }
    if (group === "desktop") {
      await nav(3);
      for (const [i, p] of demo.presets.entries()) {
        const response = page.waitForResponse((r) =>
          r.url().endsWith("/api/simulate"),
        );
        if (i === 0) await page.getByRole("button", { name: "Reset" }).click();
        else
          await page
            .getByLabel("Scenario", { exact: true })
            .selectOption(String(i));
        const api = await (await response).json();
        await page.waitForTimeout(120);
        assertSnapshot(api, p.result);
        const labels = await page.locator(".metric strong").allTextContents();
        assert.deepEqual(labels, [
          fmt(api.savings),
          fmt(api.days),
          api.attempts + " / " + p.settings.slots,
          fmt(api.utilization * 100) + "%",
        ]);
        const sub = await page.locator(".metric small").nth(1).textContent();
        assert.equal(
          sub,
          api.attempts
            ? fmt(api.days / api.attempts) + " days per attempt"
            : "No attempts",
        );
        await shot(
          page,
          "scenarios",
          String(i + 1) + "-" + p.name.toLowerCase().replaceAll(" ", "-"),
        );
        await page.locator(".exports summary").click();
        for (const ext of ["JSON", "CSV"]) {
          const done = page.waitForEvent("download");
          await page.getByRole("button", { name: ext, exact: true }).click();
          const content = await fs.readFile(await (await done).path(), "utf8");
          const data =
            ext === "JSON"
              ? JSON.parse(content)[0]
              : Object.fromEntries(
                  content
                    .split("\n")[0]
                    .split(",")
                    .map((k, j) => [k, content.split("\n")[1].split(",")[j]]),
                );
          for (const [k, v] of Object.entries(api))
            if (typeof v === "number") assert.equal(+data[k], v);
          assert(!("rows" in data));
        }
        await page.locator(".exports summary").click();
      }
      await nav(5);
      for (const m of [0, 0.25, 0.5, 0.75, 1, 1.25]) {
        await page.getByLabel("Research multiplier").selectOption(String(m));
        const list = demo.policies
          .filter((x) => x.truth === m)
          .sort((a, b) => b.savings - a.savings);
        const rows = await page
          .locator("tbody tr")
          .evaluateAll((rs) =>
            rs.map((r) => [...r.cells].map((c) => c.innerText.trim())),
          );
        assert.deepEqual(
          rows.map((r) => r.slice(1, 7)),
          list.map((p) => [
            fmt(p.savings),
            fmt(p.days),
            fmt(p.fees),
            String(p.selected),
            fmt(p.failures),
            String(p.hits),
          ]),
        );
      }
    }
    await page.close();
  }
  await fs.writeFile(
    root + "/geometry.json",
    JSON.stringify({ outputs, issues }, null, 2),
  );
  assert.equal(issues.length, 0);
  console.log(outputs.length, "captures", JSON.stringify(issues));
} finally {
  await browser.close();
}
