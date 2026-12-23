import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  PackageSearch,
  Route,
  SlidersHorizontal,
  Scale,
  ChartColumn,
  BookOpen,
  Layers3,
  Menu,
  X,
  ArrowRight,
  Download,
  Info,
  ChevronRight,
  RotateCcw,
  Play,
  ShieldCheck,
} from "lucide-react";
import {
  Allocation,
  Timeline,
  Metrics,
  Decision,
  Curve,
  Exposure,
  Queue,
  Policies,
  Research,
  History,
} from "./panels";
import {
  request,
  download,
  type Booking,
  type Config,
  type Result,
  type Demo,
} from "./types";
import "@fontsource-variable/inter";
import "./style.css";

const pages = [
  "Executive overview",
  "Shipment intelligence",
  "Recovery planner",
  "What-if simulator",
  "Break-even analysis",
  "Policy comparison",
  "Research & validation",
];
const icons = [
  LayoutDashboard,
  PackageSearch,
  Route,
  SlidersHorizontal,
  Scale,
  ChartColumn,
  BookOpen,
];
const descriptions = [
  "Predict delays. Prioritize interventions. Understand when recovery is worth the cost.",
  "Estimate delay risk at booking and review constrained priorities.",
  "Assign scarce intervention slots to the bookings that best meet your objective.",
  "Stress-test your recovery plan before committing resources.",
  "Find the minimum effectiveness needed to cover the cost of intervention.",
  "Compare policies under matched historical constraints.",
  "Separate historical evidence from forecasts, simulations and hindsight.",
];
const offline = import.meta.env.MODE === "pages";
type Props = { c: Config; update: (change: Partial<Config>) => void };
function Controls({ c, update }: Props) {
  const range = (
    k: keyof Config,
    label: string,
    max: number,
    min = 0,
    unit = "",
  ) => (
    <label>
      {label}
      <output>
        {String(c[k])}
        {unit}
      </output>
      <input
        type="range"
        min={min}
        max={max}
        value={Number(c[k])}
        aria-label={label}
        onChange={(e) => update({ [k]: +e.target.value })}
      />
    </label>
  );
  return (
    <article className="panel controls">
      <h2>Plan assumptions</h2>
      {range("effectiveness", "Effectiveness", 100, 0, "%")}
      <label>
        Failure condition
        <select
          value={c.outage}
          onChange={(e) => update({ outage: e.target.value })}
        >
          <option value="none">No outage</option>
          <option value="premium">Premium outage</option>
          <option value="basic">Basic outage</option>
          <option value="both">All carriers unavailable</option>
        </select>
      </label>
      <label className="check">
        <input
          type="checkbox"
          checked={c.adapt}
          onChange={(e) => update({ adapt: e.target.checked })}
        />
        Replan with stressed success
      </label>
      <p>
        {c.adapt
          ? "Re-optimize at current conditions."
          : "Hold decisions fixed as success changes."}
      </p>
      {range("budget", "Fee budget", 200)}
      {range("slots", "Available slots", 30)}
      <label>
        Decision interval
        <select
          value={c.interval}
          onChange={(e) => update({ interval: +e.target.value })}
        >
          {[0, 1, 6, 24].map((n) => (
            <option key={n} value={n}>
              {n ? n + " hours" : "Immediate"}
            </option>
          ))}
        </select>
      </label>
      <label>
        Recovery objective
        <select
          value={c.objective}
          onChange={(e) => update({ objective: e.target.value })}
        >
          <option value="net">Maximize net savings</option>
          <option value="service">Maximize days saved</option>
          <option value="margin">Require 2 units of net gain</option>
        </select>
      </label>
      {range("wait", "Extra wait", 72, 0, " h")}
      <div className="twins">
        {range("basic", "Basic fee", 20, 1)}
        {range("premium", "Premium fee", 20, 1)}
      </div>
      {range("basic_success", "Basic success", 100, 0, "%")}
      {range("premium_success", "Premium success", 100, 0, "%")}
      {range("penalty", "Failure penalty", 10)}
      <p>
        Basic recovers up to one day. Premium requires 24 hours left and
        recovers up to three. Each day is worth five simulated units.
      </p>
    </article>
  );
}
function Intake({ demo, run }: { demo: Demo; run: (b: Booking[]) => void }) {
  const [msg, set] = useState(""),
    [busy, wait] = useState(false);
  async function upload(file: File) {
    set("");
    if (file.size > 65536) {
      set("File exceeds 64 KiB.");
      return;
    }
    wait(true);
    try {
      run(
        await request<Booking[]>("/api/batch", {
          method: "POST",
          body: file,
          headers: { "Content-Type": "text/csv" },
        }),
      );
    } catch (e) {
      set((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <article className="panel">
      <div className="flex">
        <h2>Booking inputs</h2>
        <a href="./template.csv" download>
          Download CSV template
        </a>
      </div>
      <p>
        One date per file · 1–50 bookings · 64 KiB. Only use non-identifying
        booking attributes. No names, addresses or customer IDs.
      </p>
      <label>
        Batch CSV{" "}
        <input
          disabled={busy}
          type="file"
          accept=".csv"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) upload(f);
            e.target.value = "";
          }}
        />
      </label>
      {busy && <p role="status">Validating file…</p>}
      {msg && (
        <p className="red" role="alert">
          {msg}
        </p>
      )}
      <details>
        <summary>Individual shipment prediction</summary>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            set("");
            run([Object.fromEntries(new FormData(e.currentTarget)) as Booking]);
          }}
        >
          {Object.entries(demo.sample).map(([k, v]) => (
            <label key={k}>
              {(
                {
                  severity: "Delay if late (days)",
                  hours: "Remaining hours",
                  minute: "Minute of day",
                } as Record<string, string>
              )[k] || k.replaceAll("_", " ")}
              <input
                required
                name={k}
                type={
                  typeof v === "number"
                    ? "number"
                    : k === "order_date"
                      ? "date"
                      : "text"
                }
                step="any"
                defaultValue={v}
              />
            </label>
          ))}
          <button className="primary">Predict shipment</button>
        </form>
      </details>
      <p>
        Model output is line-level probability with a conformal label set.
        Uncertain means both labels remain possible. Empty sets flag unsupported
        decisions. Severity is a user assumption. Unknown categories may reduce
        reliability.
      </p>
    </article>
  );
}

function App({ demo }: { demo: Demo }) {
  const [page, go] = useState(0),
    [open, toggle] = useState(false),
    [index, select] = useState(0),
    [guide, show] = useState(false);
  const preset = demo.presets[index];
  useEffect(() => {
    const q = window.matchMedia("(min-width:1021px)");
    const reset = () => toggle(false);
    q.addEventListener("change", reset);
    return () => q.removeEventListener("change", reset);
  }, []);
  const [c, config] = useState(preset.settings),
    [r, result] = useState<Result | null>(preset.result);
  const [bookings, load] = useState<Booking[] | null>(null),
    [error, setError] = useState(""),
    [ready, status] = useState<boolean | null>(null);
  const [pending, setPending] = useState(false);
  const [confirmed, setConfirmed] = useState(c);
  useEffect(() => {
    if (!open) return;
    document
      .querySelector<HTMLButtonElement>('button[aria-label="Close navigation"]')
      ?.focus();
    function close(event: KeyboardEvent) {
      if (event.key === "Escape") {
        toggle(false);
        requestAnimationFrame(() =>
          document
            .querySelector<HTMLButtonElement>(
              'button[aria-label="Open navigation"]',
            )
            ?.focus(),
        );
      }
    }
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);
  const [retry, reload] = useState(0);
  useEffect(() => {
    if (!offline)
      request<{ prediction: boolean }>("/api/ready")
        .then((x) => status(x.prediction))
        .catch(() => status(false));
  }, [retry]);
  useEffect(() => {
    if (offline) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const data = await request<Result>("/api/simulate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ settings: c, bookings }),
          signal: controller.signal,
        });
        if (!controller.signal.aborted) {
          result(data);
          setConfirmed(c);
          setPending(false);
          setError("");
        }
      } catch (e) {
        if (!controller.signal.aborted) {
          result(null);
          setPending(false);
          setError((e as Error).message);
        }
      }
    }, 120);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [c, bookings, retry]);
  function navigate(i: number) {
    go(i);
    toggle(false);
    window.scrollTo(0, 0);
    requestAnimationFrame(() =>
      document.querySelector<HTMLElement>("main")?.focus(),
    );
  }
  function choose(i: number) {
    const p = demo.presets[i];
    select(i);
    config(p.settings);
    load(null);
    result(p.result);
    setConfirmed(p.settings);
    setPending(false);
    setError("");
    reload((x) => x + 1);
  }
  function update(change: Partial<Config>) {
    config({ ...c, ...change });
    setPending(true);
    setError("");
  }
  function run(b: Booking[]) {
    load(b);
    result(null);
    setError("");
  }
  const historical = page > 4;
  function save(csv: boolean) {
    if (historical) download(demo.policies, csv);
    else if (r) {
      const { rows, curve, tradeoffs, ...totals } = r;
      download(
        [
          {
            source: bookings ? "prediction simulation" : "synthetic simulation",
            ...c,
            ...totals,
          },
        ],
        csv,
      );
    }
  }
  return (
    <>
      <button type="button" className="skip" onClick={() => {
        const main = document.getElementById("main");
        main?.focus();
        main?.scrollIntoView();
      }}>
        Skip navigation
      </button>
      <aside className={open ? "open" : ""}>
        <div className="logo">
          <Layers3 size={31} />
          PISDR
          <button
            aria-label="Close navigation"
            className="mobile"
            onClick={() => toggle(false)}
          >
            <X />
          </button>
        </div>
        <div className="brand">
          Supply Chain Recovery
          <br />
          Decision Intelligence
        </div>
        <nav aria-label="Primary">
          {pages.map((name, i) => {
            const Icon = icons[i];
            return (
              <div key={name}>
                {[0, 2, 5].includes(i) && (
                  <h3>
                    {i === 0
                      ? "Workspace"
                      : i === 2
                        ? "Decision tools"
                        : "Evidence"}
                  </h3>
                )}
                <button
                  aria-current={i === page ? "page" : undefined}
                  onClick={() => navigate(i)}
                >
                  <Icon size={18} />
                  {name}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="foot">
          <ShieldCheck size={18} /> Research workspace
          <small>Simulation · No live dispatch</small>
        </div>
      </aside>
      {open && (
        <button
          aria-label="Dismiss menu"
          className="shade"
          onClick={() => toggle(false)}
        />
      )}
      <div className="shell" inert={open}>
        <header>
          <button
            className="mobile"
            aria-label="Open navigation"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <span className="crumb">
            PISDR <ChevronRight size={15} />
          </span>
          {pages[page]}
          <span className="mode">
            <i />
            {historical
              ? "Research archive"
              : offline
                ? "Static demo"
                : bookings
                  ? "Prediction mode"
                  : "Synthetic demo"}
          </span>
        </header>
        <main id="main" tabIndex={-1}>
          <div className="flex title">
            <div>
              <h1>{pages[page]}</h1>
              <p>{descriptions[page]}</p>
            </div>
            <div className="actions">
              {page === 0 && (
                <button className="primary" onClick={() => navigate(3)}>
                  Open simulator <ArrowRight size={16} />
                </button>
              )}
              <details className="exports">
                <summary>
                  <Download size={15} />
                  Export
                </summary>
                <div>
                  <button
                    disabled={!historical && (!r || pending)}
                    onClick={() => save(true)}
                  >
                    CSV
                  </button>
                  <button
                    disabled={!historical && (!r || pending)}
                    onClick={() => save(false)}
                  >
                    JSON
                  </button>
                </div>
              </details>
            </div>
          </div>
          {historical ? (
            page === 5 ? (
              <Policies demo={demo} />
            ) : (
              <Research />
            )
          ) : (
            <>
              <div className="scenario">
                <label>
                  Scenario
                  <select
                    aria-label="Scenario"
                    value={bookings ? -1 : index}
                    onChange={(e) => choose(+e.target.value)}
                  >
                    {bookings && (
                      <option value="-1" disabled>
                        Booking input
                      </option>
                    )}
                    {demo.presets.map((p, i) => (
                      <option value={i} key={i}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </label>
                <button onClick={() => choose(index)}>
                  <RotateCcw size={15} /> Reset
                </button>
                <button
                  onClick={() => {
                    show(!guide);
                    if (!guide) {
                      choose(0);
                      navigate(3);
                    }
                  }}
                >
                  <Play size={14} />
                  {guide ? "End guide" : "Guided demo"}
                </button>
                <small>
                  {offline
                    ? "Precomputed examples"
                    : bookings
                      ? "Model + assumptions"
                      : "Python simulation"}
                </small>
              </div>
              {guide && (
                <div className="notice flex">
                  <div>
                    Step {index + 1} / {demo.presets.length} · {preset.guide}
                    {!offline &&
                      preset.settings.outage === "premium" &&
                      page === 3 &&
                      " Toggle “Replan with stressed success” to compare the allocation."}
                  </div>
                  <button
                    onClick={() =>
                      index === demo.presets.length - 1
                        ? show(false)
                        : choose(index + 1)
                    }
                  >
                    {index === demo.presets.length - 1
                      ? "Finish"
                      : "Next scenario"}{" "}
                    <ArrowRight size={15} />
                  </button>
                </div>
              )}
              {page === 1 &&
                (offline || ready === false ? (
                  <div className="notice">
                    Prediction unavailable. Synthetic examples remain available.
                    Use a local trusted model for inference.
                  </div>
                ) : ready ? (
                  <Intake demo={demo} run={run} />
                ) : (
                  <p>Checking prediction availability…</p>
                ))}
              {error && (
                <div className="notice red" role="alert">
                  {error}
                  <button
                    onClick={() => {
                      setError("");
                      reload((x) => x + 1);
                    }}
                  >
                    Retry
                  </button>
                </div>
              )}
              {!r && !error && (
                <div role="status" className="loading metrics">
                  Recalculating plan…
                </div>
              )}
              {pending && (
                <div className="updating" role="status">
                  Recalculating...
                </div>
              )}
              {r && page === 0 && <Decision r={r} c={confirmed} />}
              {r && <Metrics r={r} c={confirmed} />}
              <div className={page >= 2 && !offline ? "workbench" : "stack"}>
                {page >= 2 && !offline && <Controls c={c} update={update} />}
                {r && (
                  <div className="stack">
                    {page === 0 && (
                      <div className="grid">
                        <Curve r={r} c={confirmed} />
                        <Allocation r={r} />
                      </div>
                    )}
                    {page === 2 && <><Timeline key={confirmed.objective} r={r} c={confirmed}/><Allocation r={r} /></>}
                    {page >= 3 && (
                      <>
                        <Curve r={r} c={confirmed} />
                        <Exposure r={r} c={confirmed} />
                      </>
                    )}
                    <div className="notice">
                      <Info size={18} />
                      <div>
                        <b>Assumptions drive these results.</b> Basic{" "}
                        {confirmed.basic_success}% · Premium{" "}
                        {confirmed.premium_success}% · Effectiveness{" "}
                        {confirmed.effectiveness}%.{" "}
                        {bookings
                          ? "Delay duration is user-supplied."
                          : "Booking risks and delays are synthetic."}{" "}
                        Limited slots mean some late bookings are better left
                        alone. Savings are simulated units, not measured
                        financial returns.
                      </div>
                    </div>
                    {page === 0 && <History />}
                    {(page === 1 || page === 2 || page === 3) && (
                      <Queue r={r} />
                    )}
                  </div>
                )}
              </div>
            </>
          )}
          <footer>
            Research prototype · Predictions are uncertain. No intervention is
            executed.
            {historical
              ? " Exports include all six-hour research scenarios."
              : ""}
            {" · "}
            <a href="./THIRD_PARTY_NOTICES.txt">Third-party notices</a>
          </footer>
        </main>
      </div>
    </>
  );
}
const root = createRoot(document.getElementById("root")!);
root.render(<p role="status">Loading decision workspace…</p>);
request<Demo>("./demo.json")
  .then((d) => root.render(<App demo={d} />))
  .catch(() =>
    root.render(
      <p role="alert">
        Unable to load examples.{" "}
        <button onClick={() => location.reload()}>Retry</button>
      </p>,
    ),
  );
