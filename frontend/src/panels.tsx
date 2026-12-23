import { useState } from "react";
import { Boxes, Clock3, Coins, Target } from "lucide-react";
import { fmt, pct, names, type Demo, type Config, type Result } from "./types";

export function Decision({ r, c }: { r: Result; c: Config }) {
  const held = !r.attempts;
  const decision = held
    ? "Hold all bookings"
    : r.savings < 0
      ? "Withhold this plan"
      : r.savings > 0
        ? "Proceed with the selected plan"
        : "Break-even · no net advantage";
  return (
    <article
      className={"panel decision " + (r.savings < 0 ? "loss" : "")}
      aria-live="polite"
    >
      <div className="flex">
        <h2>{decision}</h2>
        <span className="badge">
          Simulation · {c.effectiveness}% effectiveness
        </span>
      </div>
      <p>
        {held ? (
          "No attempts meet the current constraints and objective."
        ) : (
          <>
            The proposed{" "}
            {r.attempts === 1 ? "intervention" : r.attempts + " interventions"}{" "}
            would use {r.spend} of {c.budget} fee units for an expected net{" "}
            {r.savings < 0 ? "loss" : "gain"} of {fmt(Math.abs(r.savings))}{" "}
            units.{" "}
          </>
        )}
        {held
          ? r.opportunity > 0
            ? " The net objective could add " + fmt(r.opportunity) + " units."
            : " No fees or recovery are expected."
          : r.savings < 0
            ? "Abstaining avoids this modeled loss."
            : r.savings > 0
              ? "This beats doing nothing under the current assumptions."
              : "Abstaining costs the same."}
      </p>
      <p>
        {r.threshold === null
          ? held
            ? "No break-even point without actions."
            : "No attainable break-even under these conditions."
          : "Break-even requires " +
            pct(r.threshold) +
            " of assumed success."}{" "}
        {c.effectiveness > 0
          ? "Halving effectiveness to " + fmt(c.effectiveness / 2) + "%"
          : "At zero effectiveness"}{" "}
        gives {fmt(r.half_savings)} net units for these same actions.
      </p>
      <small>
        Units are comparison points, not money. Each day saved earns 5 points
        before fees and failure penalties.
      </small>
    </article>
  );
}

export function Metrics({ r, c }: { r: Result; c: Config }) {
  return (
    <div className="metrics">
      {[
        [
          Coins,
          "Simulated net savings",
          fmt(r.savings),
          "units vs. no intervention",
        ],
        [
          Clock3,
          "Expected days saved",
          fmt(r.days),
          r.days_per_attempt === null
            ? "No attempts"
            : fmt(r.days_per_attempt) + " days per attempt",
        ],
        [
          Target,
          "Interventions",
          r.attempts + " / " + c.slots,
          "available slots used",
        ],
        [
          Boxes,
          "Budget utilization",
          pct(r.utilization),
          r.spend + " of " + c.budget + " fee units",
        ],
      ].map(([Icon, title, v, sub]: any, i) => (
        <article key={title} className={"metric m" + i}>
          <div>
            <Icon size={18} />
            {title}
          </div>
          <strong className={i === 0 && r.savings < 0 ? "red" : ""}>{v}</strong>
          <small>{sub}</small>
        </article>
      ))}
    </div>
  );
}

export function Curve({ r, c }: { r: Result; c: Config }) {
  const [key, set] = useState<"days" | "savings" | "failed">("savings");
  const values = r.curve.map((p) => p[key]);
  const lo = Math.min(0, ...values),
    hi = Math.max(1, ...values);
  const step = Math.max(1, Math.ceil((hi - lo) / 4)),
    top = Math.ceil(hi / step) * step;
  const bottom = Math.floor(lo / step) * step;
  const y = (v: number) => 18 + (176 * (top - v)) / (top - bottom);
  const x = (v: number) => 54 + v * 500;
  const line = r.curve
    .map((p) => x(p.effectiveness) + "," + y(p[key]))
    .join(" ");
  const now = x(c.effectiveness / 100),
    val = y(r[key]);
  return (
    <article className="panel curve">
      <div className="flex">
        <h2>Effectiveness sensitivity</h2>
        <select
          aria-label="Sensitivity measure"
          value={key}
          onChange={(e) => set(e.target.value as typeof key)}
        >
          <option value="savings">Net savings</option>
          <option value="days">Days saved</option>
          <option value="failed">Failed attempts</option>
        </select>
      </div>
      <p>
        Fixed actions ·{" "}
        {key === "savings"
          ? "simulated units vs. no action"
          : key === "days"
            ? "expected days"
            : "expected count"}
      </p>
      <svg
        role="img"
        aria-label={
          key +
          " from " +
          fmt(values[0]) +
          " to " +
          fmt(values[20]) +
          " at full assumed effectiveness"
        }
        viewBox="0 0 584 236"
      >
        {Array.from(
          { length: 1 + (top - bottom) / step },
          (_, i) => top - i * step,
        ).map((v) => (
          <g key={v}>
            <line
              x1="54"
              x2="554"
              y1={y(v)}
              y2={y(v)}
              stroke={v === 0 ? "#8495a8" : "#e3ebf3"}
              strokeDasharray={v === 0 ? "5 4" : ""}
            />
            <text x="44" y={y(v) + 5} textAnchor="end">
              {v}
            </text>
          </g>
        ))}
        {[0, 0.2, 0.4, 0.6, 0.8, 1].map((v) => (
          <text key={v} x={x(v)} y="222" textAnchor="middle">
            {pct(v)}
          </text>
        ))}
        <defs>
          <pattern
            id="loss-stripe"
            width="8"
            height="8"
            patternUnits="userSpaceOnUse"
          >
            <rect width="8" height="8" fill="#fff1ed" />
            <path d="M0 8 L8 0" stroke="#db9388" strokeWidth="1.25" />
          </pattern>
          <clipPath id="loss-zone">
            <rect
              x="54"
              y={y(0)}
              width="500"
              height={Math.max(0, 194 - y(0))}
            />
          </clipPath>
        </defs>
        <polygon
          points={"54," + y(0) + " " + line + " 554," + y(0)}
          fill="#e0f5f3"
          opacity=".76"
        />
        {key === "savings" && lo < 0 && (
          <polygon
            points={"54," + y(0) + " " + line + " 554," + y(0)}
            clipPath="url(#loss-zone)"
            fill="url(#loss-stripe)"
          />
        )}
        <polyline
          points={line}
          stroke="#008476"
          strokeWidth="3.4"
          fill="none"
        />
        {key === "savings" && lo < 0 && (
          <polyline
            points={line}
            clipPath="url(#loss-zone)"
            stroke="#a4362c"
            strokeWidth="3.4"
            fill="none"
          />
        )}
        {r.threshold !== null && r.threshold <= 1 && key === "savings" && (
          <g>
            <line
              x1={x(r.threshold)}
              x2={x(r.threshold)}
              y1="10"
              y2="194"
              stroke="#bd650b"
              strokeDasharray="4 4"
              strokeWidth="2"
            />
            <circle cx={x(r.threshold)} cy={y(0)} r="5" fill="#bd650b" />
          </g>
        )}
        <circle
          cx={now}
          cy={val}
          r="7"
          stroke="white"
          strokeWidth="3"
          fill="#2459c5"
        />
      </svg>
      {key === "savings" && (
        <div className="legend zones">
          {lo < 0 && <span className="negative">− Loss · striped</span>}
          {values[20] > 0 && <span>+ Gain · solid</span>}
          <span>0 = no action</span>
        </div>
      )}
      <div className="legend">
        <span>
          <i />
          Current {c.effectiveness}% · {fmt(r[key])}
        </span>
        <span>
          <i className="amber" />
          Break-even {pct(r.threshold)}
        </span>
      </div>
    </article>
  );
}

export function Allocation({ r }: { r: Result }) {
  const counts = ["Premium", "Basic", "Hold"].map(
    (k) => r.rows.filter((a) => a.action === k).length,
  );
  const colors = ["#087f79", "#4278dd", "#dbe5f0"];
  let offset = 0;
  return (
    <article className="panel">
      <h2>Action mix</h2>
      <p>{r.orders} bookings evaluated</p>
      <div className="ring">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          {counts.map((n, i) => {
            const part = (100 * n) / r.orders,
              start = offset;
            offset += part;
            return (
              <circle
                key={i}
                cx="60"
                cy="60"
                r="50"
                pathLength="100"
                fill="none"
                stroke={colors[i]}
                strokeWidth="15"
                strokeDasharray={part + " " + (100 - part)}
                strokeDashoffset={-start}
              />
            );
          })}
        </svg>
        <div>
          <strong>{r.attempts}</strong>attempts
        </div>
      </div>
      {counts.map((n, i) => (
        <div key={i} className="flex line">
          <span>
            <i style={{ background: colors[i] }} />
            {["Premium", "Basic", "Hold"][i]}
          </span>
          <b>{n}</b>
        </div>
      ))}
    </article>
  );
}

export function Exposure({ r, c }: { r: Result; c: Config }) {
  return (
    <article className="panel">
      <h2>Break-even intelligence</h2>
      <p>
        {r.threshold === null
          ? r.attempts
            ? "No attainable break-even under this outage."
            : "No spend or recovery when all actions are held."
          : "This plan needs " +
            pct(r.threshold) +
            " of assumed success to cover fees and failure penalties."}{" "}
        {r.savings < 0
          ? "Withholding intervention avoids a modeled loss of " +
            fmt(-r.savings) +
            " units."
          : r.savings > 0
            ? "Holding all actions gives up " +
              fmt(r.savings) +
              " modeled units."
            : "No modeled net gain."}
      </p>
      <div className="bars">
        {[
          ["Fees committed", r.spend, c.budget],
          ["Expected failures", r.failed, r.attempts],
          ["Unused slots", c.slots - r.attempts, c.slots],
        ].map(([label, n, max]) => (
          <div key={label}>
            <div className="flex">
              {label}
              <b>
                {fmt(+n)} / {max}
              </b>
            </div>
            <progress value={+n} max={+max || 1} aria-label={String(label)} />
          </div>
        ))}
      </div>
      <p>
        Zero-success downside <b>{fmt(r.downside)} units</b>. Every unsuccessful
        attempt costs its fee plus {c.penalty}.{" "}
        {c.objective === "margin" &&
          "Net objective minus margin policy: " +
            fmt(r.opportunity) +
            " units."}
      </p>
      <h2 style={{ marginTop: 18 }}>Objective trade-offs</h2>
      <p>
        Each batch spends from the same daily budget. An early action with a small
        gain can use the last slot before a better opportunity arrives. A stricter
        margin can preserve that slot, but it can also leave it unused.
      </p>
      {r.tradeoffs.map((t, i) => (
        <div className="line flex" key={i}>
          <b>{["Net savings", "Days saved", "Conservative margin"][i]}</b>
          <span>
            {fmt(t.savings)} units · {fmt(t.days)} days · {t.spend} fees
          </span>
          <progress
            aria-label={t.objective + " budget used"}
            value={t.spend}
            max={c.budget || 1}
          />
        </div>
      ))}
    </article>
  );
}

export function Queue({ r }: { r: Result }) {
  const [filter, set] = useState("All"),
    [sort, order] = useState<
      "priority" | "probability" | "remaining" | "savings"
    >("priority");
  const rows = r.rows
    .filter((x) => filter === "All" || x.action === filter)
    .sort((a, b) =>
      sort === "remaining" ? a[sort] - b[sort] : b[sort] - a[sort],
    );
  return (
    <article className="panel">
      <div className="flex">
        <h2>Shipment queue · {rows.length}</h2>
        <div className="actions">
          <select
            aria-label="Filter actions"
            value={filter}
            onChange={(e) => set(e.target.value)}
          >
            {["All", "Premium", "Basic", "Hold"].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          <select
            aria-label="Sort shipments"
            value={sort}
            onChange={(e) => order(e.target.value as typeof sort)}
          >
            <option value="priority">Highest priority</option>
            <option value="probability">Highest risk</option>
            <option value="remaining">Least time</option>
            <option value="savings">Highest savings</option>
          </select>
        </div>
      </div>
      <p>
        Priority is the best eligible score before limits, in days for the
        service objective and net units otherwise. Earlier batches may consume
        available slots.
      </p>
      {!rows.length ? (
        <p role="status">No matching bookings. Change the action filter.</p>
      ) : (
        <div
          className="scroll"
          tabIndex={0}
          role="region"
          aria-label="Shipment decisions"
        >
          <table>
            <thead>
              <tr>
                {[
                  "Row",
                  "Priority",
                  "Late risk",
                  "Evidence",
                  "Delay if late",
                  "Time left",
                  "Eligible",
                  "Action",
                  "Net units",
                  "Rationale",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((x) => (
                <tr key={x.ref}>
                  <td data-label="Row">#{x.ref}</td>
                  <td data-label="Priority">{fmt(x.priority)}</td>
                  <td data-label="Late risk">{pct(x.probability)}</td>
                  <td data-label="Evidence">{x.uncertainty}</td>
                  <td data-label="Delay if late">{x.severity} d</td>
                  <td data-label="Time left">{fmt(x.remaining)} h</td>
                  <td data-label="Eligible">{x.eligible}</td>
                  <td data-label="Action">
                    <span className={"badge " + x.action}>{x.action}</span>
                  </td>
                  <td data-label="Net units">{fmt(x.savings)}</td>
                  <td data-label="Rationale">{x.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </article>
  );
}

export function Policies({ demo }: { demo: Demo }) {
  const [truth, set] = useState(1);
  const list = demo.policies
    .filter((x) => x.truth === truth)
    .sort((a, b) => b.savings - a.savings);
  const max = Math.max(...list.map((p) => Math.abs(p.savings)));
  return (
    <article className="panel">
      <div className="flex">
        <h2>Cost versus service</h2>
        <select
          aria-label="Research multiplier"
          value={truth}
          onChange={(e) => set(+e.target.value)}
        >
          {[0, 0.25, 0.5, 0.75, 1, 1.25].map((x) => (
            <option key={x} value={x}>
              {pct(x)} success multiplier
            </option>
          ))}
        </select>
      </div>
      <p>
        Precomputed DataCo replay · 15,396 orders · six-hour batches · six slots
        and 24 fee units per day. Independent of your live plan.
      </p>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Research policies"
      >
        <table>
          <thead>
            <tr>
              {[
                "Policy",
                "Simulated net units",
                "Days saved",
                "Fees",
                "Attempts",
                "Failures",
                "Severe hits",
                "95% interval¹",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.map((p) => {
              const ci = demo.intervals.find((i) => i.other === p.policy)!;
              return (
                <tr key={p.policy}>
                  <td data-label="Policy">{names[p.policy]}</td>
                  <td data-label="Net units">
                    <div className="flex">
                      {fmt(p.savings)}
                      <span className="spark">
                        <b
                          style={{
                            width: (Math.abs(p.savings) * 100) / max + "%",
                            background: p.savings < 0 ? "#bc5360" : "#078477",
                          }}
                        />
                      </span>
                    </div>
                  </td>
                  <td data-label="Days saved">
                    {fmt(p.days)}{" "}
                    <progress
                      aria-label={names[p.policy] + " days"}
                      value={p.days}
                      max={Math.max(1, ...list.map((x) => x.days))}
                    />
                  </td>
                  <td data-label="Fee units">{fmt(p.fees)}</td>
                  <td data-label="Attempts">{p.selected}</td>
                  <td data-label="Failures">{fmt(p.failures)}</td>
                  <td data-label="Severe hits">{p.hits}</td>
                  <td data-label="95% interval">
                    {truth === 1 && p.policy !== "expected"
                      ? fmt(ci.low) + " to " + fmt(ci.high)
                      : "—"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p>
        ¹ Expected-cost savings minus each comparator, paired by week at 100%
        only. Intervals spanning zero are inconclusive. At nominal success
        greedy gained 33 units over exact planning. Across the frozen stress
        grid, CVaR abstained and tied no action.
      </p>
    </article>
  );
}

export function History() {
  return (
    <article className="panel">
      <div className="flex">
        <h2>Historical exposure</h2>
        <span className="badge">DataCo · rolling evaluation</span>
      </div>
      <div className="history">
        {[
          ["15,396", "Orders evaluated"],
          [pct(8441 / 15396), "Late prevalence"],
          ["1,138", "Severe delays ≥ 3 days"],
          ["1,654", "Review slots at daily 10%"],
        ].map(([n, t]) => (
          <div key={t}>
            <strong>{n}</strong>
            <small>{t}</small>
          </div>
        ))}
      </div>
    </article>
  );
}

export function Research() {
  return (
    <>
      <History />
      <div className="grid equal">
        {[
          [
            "Severity & drift · historical",
          "Across three order folds, schedule mix shifted by 0.33%, 0.54% and 0.84% in total variation from training. Mean delay RMSE was 0.894 days for schedule alone and 0.901 with boosted calendar and basket features. Permuting schedule caused the largest error increase. This offline diagnostic does not measure current traffic.",
        ],
        [
          "Historical observations",
            "180,519 DataCo lines represent 65,752 orders. The recorded shipping duration is not a customer receipt timestamp. Cancellations stay in the denominator with zero excess. All periods are exploratory.",
          ],
          [
            "Prediction & calibration",
            "Saved line model: average precision 0.8092, ROC-AUC 0.7340, Brier 0.1968. Across three 90-day order folds with seven-day maturity gaps, isotonic calibration worsened mean Brier from 0.1958 to 0.1960. Prediction sets do not guarantee individual accuracy.",
          ],
          [
            "Within scheduled duration",
            "All 1,138 rolling severe delays had two-day schedules. Within this group, boosted severe ranking improved average precision in only one of three folds. Weighted review found 620 cases, schedule 608 and risk alone 83.",
          ],
          [
            "Independent Olist comparison",
            "19,643 Brazilian test deliveries. Calendar features moved average precision from 0.04310 to 0.04410 and worsened Brier from 0.04044 to 0.04134. This tested prediction, not the DataCo artifact or treatment effects.",
          ],
          [
            "Hindsight bounds",
            "Perfect knowledge at 10% daily review found 1,065 severe cases. Capping removable delay at three days gives 2.6433 days per full review slot. A 72-hour warning was impossible for severe cases at booking. Hindsight never enters planning.",
          ],
          [
            "Simulation limits",
            "With 80% success and a three-day cap the premium expectation cannot exceed 2.4 days per attempt. Fees, failures, rescue windows and success are assumed. No measured savings, causal recovery or three-day average is established.",
          ],
        ].map(([title, text]) => (
          <article key={title} className="panel">
            <h2>{title}</h2>
            <p>{text}</p>
          </article>
        ))}
      </div>
    </>
  );
}

export function Timeline({r,c}:{r:Result;c:Config}) {
  const [objective,setObjective] = useState(c.objective);
  const active = r.tradeoffs.find(t=>t.objective===objective);
  if (!active?.timeline?.length) return <p>Batch history unavailable.</p>;
  return <article className="panel">
    <h2>Intraday decisions</h2>
    <p>Compare the same bookings under each rule. After a batch closes, fees and slots stay committed. Times are booking-day cutoffs before any extra wait.</p>
    <label>Timeline policy{" "}
    <select value={objective} onChange={e=>setObjective(e.target.value)}>
      <option value="net">Net savings</option><option value="margin">Conservative margin</option>
      <option value="service">Days saved</option>
    </select></label>
    <p aria-live="polite">Day total · {fmt(active.savings)} simulated units · {fmt(active.days)} expected days saved</p>
    <div className="ledger" tabIndex={0} role="region" aria-label="Resources after each batch">
      <table><thead><tr>{["Close","Attempts","Budget left (units)","Slots left","Batch net (units)"].map(s=><th scope="col" key={s}>{s}</th>)}</tr></thead>
      <tbody>{active.timeline.map(b=><tr key={b.minute}>
        <th scope="row">{String(Math.floor(b.minute/60)).padStart(2,"0")}:{String(b.minute%60).padStart(2,"0")}</th>
        <td data-label="Attempts">{b.attempts}</td><td data-label="Budget left (units)">{b.funds_left} {c.budget>0 && <meter aria-label="Unspent units" max={c.budget} value={b.funds_left}/>}</td>
        <td data-label="Slots left">{b.slots_left}</td><td data-label="Batch net (units)">{fmt(b.net)}</td></tr>)}</tbody></table>
    </div>
    <p>The margin rule skips gains below two units. Unspent funds can buy a later offer, but waiting can also leave slots idle. These rules do not forecast arrivals.</p>
    <details><summary>What if we priced future opportunities?</summary>
    <p>Separate exploratory DataCo replay · 270 days, six slots and 24 units daily. Forecasting the value of remaining resources earned 2,080.2 simulated units versus 2,025.4 for fixed pacing. The difference of 54.8 was inconclusive (adjusted interval −258.45 to 355.51). Pacing caught 112 of 297 severe arrivals from 18:00 onward versus 58 for forecasting. Halving success erased both gains.</p></details>
  </article>;
}
