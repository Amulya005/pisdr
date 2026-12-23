# PISDR review package

Work stayed on feature/recovery-optimization. No commits, deployments, model replacements or raw exports. The original 14 untracked files remain in place. The existing API and one-offer planner are unchanged. The new multiple-choice solver is a research module, with integer-budget memory growing with orders times slots times budget.

Read phase7_independent_audit.md for artifact verification, competitive_advantage.md for baseline comparisons, ablation_study.md for assumptions and metric definitions, and three_day_feasibility.md for bounds. The evidence supports exposure ranking. The simulation is sensitive to efficacy and does not establish real recovery. Neither a fresh external test nor a causal intervention study was available.

## Reproduce from the repository root in PowerShell

Use the existing trusted local model and raw CSV. The commands regenerate aggregate CSV tables and print the diagnostics archived here.

~~~powershell
$py = '.venv\Scripts\python'
$env:OMP_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
& $py -m compileall -q src scripts tests
& $py -m pytest -q -p no:cacheprovider --basetemp=".venv/check-$([guid]::NewGuid())"
foreach ($name in 'audit_delay','recovery_demo','recovery_model','recovery_replay','review_value') {
    & $py "scripts/$name.py"
}
& $py scripts/recovery_model.py --local-model
& $py scripts/phase7.py
~~~

The original suite first returned 89 passes and 16 temporary-directory permission errors. A fresh writable base yielded 105 passes. The expanded suite passed 116 tests in 3.87 seconds with one Starlette/AnyIO deprecation warning. Byte compilation passed. The new tests cover exhaustive small solver comparisons, validation, expiration, cancellation costs and chronological gaps. All 152 policy/scenario rows passed aggregate capacity, spend, regret and service ceiling checks. The final phase7 run measured 38.31 seconds and 552,177,664 bytes peak Windows Python working set. Timings vary. Optional external boosters were unavailable.

Both demos, synthetic and local-model scoring, replay, historical audit and review completed. The synthetic replay shows the service objective can lose money (first seed block -319.09 per batch against +19.52 for net). The local model demo still uses fabricated offers. See the full logs below.

## File inventory

* Modified .gitignore only to expose five named aggregate tables.
* Added scripts/phase7.py, src/pisdr/capacity.py and tests/test_capacity.py.
* Added reports/phase7_independent_audit.md, reports/three_day_feasibility.md, reports/ablation_study.md, reports/competitive_advantage.md and this reports/project_completion_review.md.
* Added reports/model_comparison.csv, reports/recovery_policy_comparison.csv, reports/review_capacity.csv, reports/policy_folds.csv and reports/paired.csv.
* Added logs in reports/ named audit_delay.txt, recovery_demo.txt, recovery_model.txt, local_demo.txt, recovery_replay.txt, review_value.txt, reproduction.txt and original_tests.txt (final full suite).
