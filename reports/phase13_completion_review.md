# PISDR phases 8 through 13

## Decision summary

1. **Limitation.** Ranking by lateness omits recoverability. A profitable nominal plan became loss-making with weaker intervention success, while severe ranking within the relevant schedule remained weak.
2. **Implementation.** Added online two-offer planning with irreversible decisions, known resources, break-even checks, lower bounds, joint scenarios, minimax regret, CVaR, deliberate abstention and pacing.
3. **Strongest simple comparison.** CVaR tied no action on the frozen primary stress grid. It did not beat the strongest simple baseline.
4. **Magnitude.** Both scored zero. CVaR avoided 512.4 simulated units of greedy losses on average but forfeited 1,798.8 units at nominal efficacy.
5. **Significance.** The primary difference and interval are exactly zero. The predeclared operational criterion failed. Greedy outperformed nominal exact planning by 33 units (paired 95% interval 7.80 to 62.00), a small secondary contrast.
6. **Failure.** At half effectiveness exact planning lost 2,859.6 and greedy lost 2,823.6. Timing, correlated outages, adverse dependence and binding resources change the result. Extreme conservatism misses profitable opportunities.
7. **Simulation.** Outcomes of interventions, service improvements, fee schedules, budgets, window rules and efficacy distributions are assumed. Historical shipment durations and Olist receipt dates are observations.
8. **Claim limits.** No measured treatment effect, commercial superiority, current live performance, three-day average recovery or actual financial return follows.
9. **Defensible interview claim.** I built and tested an online constrained planner and showed when its added complexity fails to improve decisions. I replicated a booking-time prediction comparison on independent Brazilian orders and kept causal questions separate.
10. **Complexity.** No consistent case for a more complex predictor or solver emerged. Schedule-only remains competitive. With credible nominal efficacy greedy is inexpensive. Without credible efficacy, withholding spend is defensible under the tested downside criterion.

## Evidence and files

* [Frozen criteria](../docs/phase13_protocol.md), [effectiveness](effectiveness_uncertainty.md), [timing](intervention_timing.md), [within-schedule analysis](within_schedule_analysis.md), [external study](external_validation.md), [business analysis](business_value.md), [remaining gaps](research_gap_assessment.md).
* Tables in reports/ include robust_policy_comparison.csv, phase13_intervals.csv, phase13_folds.csv and within_schedule.csv. Added corresponding exceptions to .gitignore. Logs are phase13_run.txt and phase13_tests.txt.
* Added src/pisdr/robust.py, scripts/phase13.py, scripts/external13.py and tests/test_robust.py. Existing planners, model artifacts and reports are unchanged. No dependency changes. LightGBM and CatBoost were absent. All DataCo comparisons remain exploratory.

## Reproduction

From the repository root with the existing environment, run the following in PowerShell. The final command requires internet access for the public Olist mirror. It prints aggregate results and retains no raw download.

~~~powershell
$py = '.venv\Scripts\python'
$env:OMP_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
& $py -m compileall -q src scripts tests
& $py -m pytest -q -p no:cacheprovider --basetemp=".venv/check-$([guid]::NewGuid())"
& $py scripts/phase13.py
& $py scripts/external13.py
~~~

Compilation passed. The complete regression suite passed 146 tests in 4.02 seconds with one Starlette/AnyIO deprecation warning. Thirty new tests cover exact objective values against enumeration, prefix invariance, windows, break-even, input checks and pacing. The experiment checked feasibility per day. All 270 aggregate rows respected resource limits and nonnegative hindsight regret.

The DataCo experiment ran in 40.27 seconds with peak process working set 426,860,544 bytes on Windows. Timing precedes final input validation guards. Synthetic mean milliseconds per call over five repeats follow. Batch sizes use floor(n/10) slots and four fee units per slot. These are local microbenchmarks, excluding training, with no throughput guarantee.

|Orders|Exact nominal|Greedy|Robust MILP|Minimax MILP|
|---|---:|---:|---:|---:|
|15|0.140|0.102|2.887|2.784|
|60|0.710|0.154|11.736|13.224|
|240|4.158|0.196|125.600|146.754|

The dynamic program grows with orders times slots times budget. Greedy sorts offers. The mixed integer implementation constructs dense constraints and can become expensive well before production scale. No deployment or repository publication was performed.
