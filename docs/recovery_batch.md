# Recovery decisions under shared limits

Run from the PISDR root with the existing dependencies installed.

    python -m pytest tests/test_recovery_batch.py -q
    python scripts/recovery_demo.py
    python scripts/recovery_replay.py

The demo uses synthetic probabilities. To consume actual predictions, retain a stable shipment ID for each request to POST /predict. Build predictions[shipment_id] from the corresponding response JSON. Pass that mapping and a list of Offer objects to pisdr.recovery.plan with integer slots and budget. The adapter consumes late_probability only. It neither calls the API nor estimates intervention effectiveness. Never join by response order. Use only information available before dispatch.

One batch has one quote per shipment, one shared integer dollar budget and one slot per selected shipment. The sparse dynamic program considers each offer once, excludes expired offers, and maximizes additive expected net savings, total recovered days or the expected count recovering at least three days. The latter two can lose money. No target optimizes the mean per selection. Large dollar budgets may require another solver.

The loss function follows PISDR default simulator assumptions only. Conditional delays are uniform over 1–6 days. Action success is independent of delay given the quote and the fee is always paid for a selected action. Recovery cannot exceed realized delay. These are simulation assumptions.

## Matched replay

Each row uses the same 500 batches of 40 within its scenario, shared across objectives. Savings are simulated per batch against no action. Mean days includes unsuccessful selections.

| Scenario | Objective | Selected | Total days | Mean days | At least 3 days | Savings |
|---|---|---:|---:|---:|---:|---:|
| Base | Net savings |643|866|1.347|153|19.52|
| Base | Days |2487|3550|1.427|717|-319.09|
| Base | Three-plus count |2445|3458|1.414|772|-316.00|
| Stress | Net savings |1480|1927|1.302|334|122.77|
| Stress | Days |1477|2391|1.619|498|72.87|
| Stress | Three-plus count |1462|2265|1.549|509|67.29|

These are exploratory replays of existing lab seeds. The stress setting changes prices, slots and budget together. No real shipping improvement or three-day average has been established. Validate with fresh seeds and independently measured action success before operational use.
