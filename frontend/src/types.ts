export type Config = {
  budget: number;
  slots: number;
  basic: number;
  premium: number;
  basic_success: number;
  premium_success: number;
  effectiveness: number;
  penalty: number;
  wait: number;
  interval: number;
  outage: string;
  objective: string;
  severe: boolean;
  adapt: boolean;
};
export type Booking = Record<string, string | number>;
export type Row = {
  ref: number;
  probability: number;
  uncertainty: string;
  severity: number;
  remaining: number;
  eligible: string;
  action: string;
  reason: string;
  priority: number;
  savings: number;
};
export type Result = {
  tradeoffs: {
    timeline?: { minute: number; attempts: number; slots_left: number; funds_left: number; net: number }[];
    objective: string;
    days: number;
    savings: number;
    spend: number;
  }[];
  days_per_attempt: number | null;
  half_savings: number;
  orders: number;
  attempts: number;
  spend: number;
  utilization: number | null;
  savings: number;
  days: number;
  failed: number;
  threshold: number | null;
  downside: number;
  opportunity: number;
  curve: {
    effectiveness: number;
    savings: number;
    days: number;
    failed: number;
  }[];
  rows: Row[];
};
export type Preset = {
  name: string;
  guide: string;
  settings: Config;
  result: Result;
};
export type Policy = {
  policy: string;
  savings: number;
  days: number;
  fees: number;
  selected: number;
  failures: number;
  hits: number;
  truth: number;
};
export type Demo = {
  presets: Preset[];
  policies: Policy[];
  sample: Booking;
  intervals: { other: string; low: number; high: number; delta: number }[];
};
export const fmt = (v: number) =>
  v.toLocaleString("en-US", { maximumFractionDigits: 2 });
export const pct = (v: number | null) =>
  v === null ? "N/A" : fmt(v * 100) + "%";
export const names: Record<string, string> = {
  expected: "Expected cost",
  greedy: "Greedy benefit",
  schedule: "Schedule only",
  none: "No action",
  severity: "Severity aware",
  paced: "Paced allocation",
  abstain: "Conservative margin",
  robust: "Robust scenarios",
  minimax: "Minimax regret",
  cvar: "CVaR",
  mean: "Scenario mean",
  lower: "Lower bound",
};
export async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    const info = await response.json().catch(() => ({}));
    throw Error(
      typeof info.detail === "string"
        ? info.detail
        : "Service unavailable. Check the API and try again.",
    );
  }
  return response.json();
}
export function download(data: Record<string, unknown>[], csv: boolean) {
  const payload = csv
    ? [
        Object.keys(data[0]).join(","),
        ...data.map((row) =>
          Object.values(row)
            .map((v) => JSON.stringify(v ?? ""))
            .join(","),
        ),
      ].join("\n")
    : JSON.stringify(data, null, 2);
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([payload], { type: csv ? "text/csv" : "application/json" }),
  );
  link.download = "pisdr-summary." + (csv ? "csv" : "json");
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 500);
}
