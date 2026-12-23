import { test, expect, afterEach } from "vitest";
import { cleanup, render, screen, fireEvent } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { Timeline, Decision, Metrics, Queue, Curve, Policies, Exposure } from "./panels";
import type { Demo } from "./types";
const demo: Demo = JSON.parse(readFileSync("./public/demo.json", "utf8"));
const { settings: c, result: r } = demo.presets[0];
afterEach(cleanup);
test("synthetic totals and units", () => {
  render(<Metrics r={r} c={c} />);
  expect(screen.getByText("11.96")).toBeTruthy();
  expect(screen.getByText("units vs. no intervention")).toBeTruthy();
});
test("filter queue", () => {
  render(<Queue r={r} />);
  fireEvent.change(screen.getByLabelText("Filter actions"), {
    target: { value: "Hold" },
  });
  expect(screen.getAllByRole("row")).toHaveLength(30);
});
test("sensitivity axes", () => {
  render(<Curve r={r} c={c} />);
  fireEvent.change(screen.getByLabelText("Sensitivity measure"), {
    target: { value: "failed" },
  });
  expect(screen.getByRole("img").getAttribute("aria-label")).toContain(
    "failed",
  );
});
test("stress and interval scope", () => {
  render(<Policies demo={demo} />);
  fireEvent.change(screen.getByLabelText("Research multiplier"), {
    target: { value: 0.5 },
  });
  expect(screen.getByText("-2,859.6")).toBeTruthy();
});
test("margin opportunity cost", () => {
  render(<Exposure r={demo.presets[7].result} c={demo.presets[7].settings} />);
  expect(
    screen.getByText(/Net objective minus margin policy: 1.36 units/),
  ).toBeTruthy();
});

test("summary warns against the loss-making plan", () => {
  const preset = demo.presets[3];
  render(<Decision r={preset.result} c={preset.settings} />);
  expect(screen.getByText("Withhold this plan")).toBeTruthy();
  expect(screen.getByText(/Halving effectiveness to 25%/)).toBeTruthy();
});
test("zero actions have no average or break-even threshold", () => {
  const preset = demo.presets[7];
  render(
    <>
      <Decision r={preset.result} c={preset.settings} />
      <Metrics r={preset.result} c={preset.settings} />
    </>,
  );
  expect(screen.getByText(/No break-even point/)).toBeTruthy();
  expect(screen.getByText("No attempts")).toBeTruthy();
});

test("all objective comparisons separate units, days and fees", () => {
  render(<Exposure r={r} c={c} />);
  expect(screen.getAllByText(/units · .* days · .* fees/)).toHaveLength(3);
  expect(screen.queryByText(/units \?/)).toBeNull();
});

test("trade-offs explain the risk of leaving capacity unused", () => {
  render(<Exposure r={r} c={c} />);
  expect(screen.getByText(/better opportunity arrives/).textContent).toContain(
    "leave it unused",
  );
});

test("timeline distinguishes resource exhaustion and later value",()=>{
  render(<Timeline r={r} c={c}/>);
  expect(screen.getByText(/Day total · 11.96/)).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Timeline policy"),{target:{value:"margin"}});
  expect(screen.getByText(/Day total · 16.99/)).toBeTruthy();
  expect(screen.getByText("24:00")).toBeTruthy();
});
