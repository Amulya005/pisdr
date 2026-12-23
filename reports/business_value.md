# Simulated value and failure modes

All values are arbitrary units relative to doing nothing over 270 days. Positive savings favor intervention. Six-hour policies use the same 15,396 orders and 1,620 potential slots. Costs and success probabilities are assumptions.

|Policy|Attempts|Zero success|Half success|Grid mean|Nominal|1.25 times|Break-even multiplier|
|---|---:|---:|---:|---:|---:|---:|---:|
|None, lower or CVaR|0|0|0|0|0|0|undefined|
|Schedule|1617|-7518|-2954|-672|1610|3892|0.82362|
|Greedy|1613|-7446|-2823.6|-512.4|1798.8|4110|0.80543|
|Expected|1613|-7485|-2859.6|-546.9|1765.8|4078.5|0.80912|
|Severity|1616|-7452|-2925.6|-662.4|1600.8|3864|0.82317|
|Minimax regret|1298|-6261|-2384.2|-445.8|1492.6|3431|0.80750|
|Asymmetric robust|3|-12|-6|-3|0|3|1|
|One-unit margin|1038|-6228|-2300|-336|1628|3592|0.79277|
|Grid mean planner|497|-2982|-1083.2|-133.8|815.6|1765|0.78523|
|Paced|1525|-7317|-2645.8|-310.2|2025.4|4361|0.78320|

Zero success is the worst possible aggregate outcome here because fees and failure penalties are bounded and recovery is nonnegative. Retrospective portfolio break-even divides fees plus attempts by nominal gross value using observed excess. Never use that hindsight ratio for individual live selection. Below each fixed portfolio's threshold the simulated alternative of no action wins. Above it the sign turns positive under common scaling only.

## Where gains went

Nominal expected-cost planning forecast 1,953.37 units. Integrated over assumed success and observed excess it produced 1,765.8, with 1,653 simulated days saved over all 1,613 attempts, 854.2 fully resolved late orders and 327 historically severe selections. Expected failures cost 627.2 extra units plus 2,237.2 in fees on unsuccessful actions already included in spend. Total fees were 5,872. Hindsight regret was 5,062.2 versus a 6,828 oracle. CVaR avoided losses by forgoing this entire nominal opportunity. Three-day recovery remains unsupported.

Greedy gained 33 nominal units over exact forecast optimization (paired interval 7.80 to 62.00), under 0.13 units per day. Forecast optimization cannot ensure optimal realized decisions. Greedy led in the first two folds but trailed by 2.6 in the third. Grid-mean planning swung from 552 to 3.6 to 260 nominal units, illustrating sensitivity to temporal changes. These folds do not identify the cause of shift.

## Correlated and adversarial failures

For expected-cost planning, disabling premium lost 4,896.6 and disabling basic lost 822.6. A common outage every fourth seven-day block starting with the first lost 574.2. Eliminating success on all severe cases lost 2,401.4. This last adversarial dependence on hidden outcomes is restricted to evaluation. A single uniform shock per day shared across all attempts and policies produced 1,666 nominal units in one seed-13 replay. This draw illustrates dependence and cannot estimate a tail distribution. Minimax still lost 474.2 under weekly outages. Margins, pacing and optimization cannot replace measured effectiveness.

## Table guide

In robust_policy_comparison.csv, hours zero means immediate. Truth is evaluated after planning. Predicted uses the common nominal calibrated forecast, gross uses historical durations before multiplying by scenario effectiveness. Forecast_threshold averages individual model-based break-even multipliers. Failures, wasted_fees, days, resolved, savings and regret integrate success probabilities. Common_draw is a separate stochastic result. Worst_day is minimum daily integrated savings. Abstention counts all unselected orders including expiration and capacity exclusions. Unused_slots distinguishes idle capacity. Days_per_attempt includes failures and is blank for zero attempts. Fees, selections, decision seconds and predictions repeat across truths. Never sum them across scenarios.
