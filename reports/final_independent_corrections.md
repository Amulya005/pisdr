# Final independent corrections

## Release decision

The local dashboard and the static Pages candidate passed the checks below. Nothing was published. This report supersedes prior current-state counts. Earlier reviews and the previously delivered ZIP remain historical snapshots. The corrected files are in the working tree.

## Findings and corrections

1. **Fixture portability.** Python compares JSON objects recursively, with exact keys, list lengths, positions and types. Decisions, row references, integer counts, booleans, nulls and strings must match exactly. Finite floats use an absolute tolerance of 1e-12 and relative tolerance of zero. The existing independent financial reconstruction remains in place. Regression cases cover roundoff, a larger deviation, integer/boolean coercion, changed decisions and missing or extra structure. The browser audit also tolerates tiny roundoff on fractional values.
2. **Fold aggregation.** The prior export summed six hourly interval units over 90 days to 540. The configuration now belongs to the grouping key. Each of 390 fold rows has hours equal to 6. A 90-day fold still has 540 available slots, a separate quantity. The reducer explicitly lists additive fields. Forecast thresholds now average over selected actions, weighted by attempts across days. Abstention, unused slots, break-even, days per attempt and worst daily value are derived at each aggregation level. Ratios with no denominator remain blank.
3. **Trade-offs.** Objective results now separate simulated units, saved days and fees with middle dots. A React test checks all three objectives.
4. **Guidance.** All eight presets describe their fixed assumptions. The limited-budget preset reduces fee authority, not offer prices. Only the live simulator prompts visitors to replan during a premium outage. Its fixed example loses 42 simulated units. The static guide contains no replanning instruction. The walkthrough identifies local-only features.
5. **Documentation.** README points here for verified counts and distinguishes historical results from the current product. The model-backed walkthrough and the offline preview have distinct prerequisites. The proposed source inventory is separate from the public file set.

## Numerical verification

The isolated Phase 13 reproduction wrote to a scratch folder. All 270 policy records matched the original except fresh runtime measurements. The paired intervals and within-schedule results matched. The corrected fold export retains historical timing values by matching fold, policy and truth. No decision, score, outcome total or historical finding was changed to improve performance.

All **130 of 130** six-hour policy/truth records reconcile against three folds each, including the untuned prior and all stress scenarios. Counts and fee totals match exactly. Worst day uses the minimum. Ratios use recomputed numerators and denominators. Maximum absolute savings discrepancy after summing separately serialized fold totals was 4.55 × 10⁻¹³. The corresponding maximum for gross value was 1.82 × 10⁻¹². The separate fold-sum check permits up to four floating-point spacings at the total or 1e-12, whichever is larger. This allowance does not apply to fixture comparisons.

## Verification results

|Check|Outcome|
|---|---|
|Python|196 passed, zero failures. One pre-existing Starlette/AnyIO deprecation warning|
|React components|8 passed, zero failures|
|TypeScript and Vite|Production and Pages builds passed|
|Playwright, Microsoft Edge|7 passed, zero failures, including mobile, keyboard, selected axe checks, inference and error recovery|
|Static subpath|All eight guide steps and all seven sections passed under /pisdr/ on a files-only server. No API or external requests and no failed asset responses|
|Additional browser audit|29 full-page captures, no reported geometry errors. Preset results, export totals and historical table values reconciled|
|Docker|Local API and web services rebuilt or reused and healthy. Trusted local model available read-only|

Run from the project root using PowerShell with the model-backed app running. The Python checks inspect the built output when present, so run them after the static build.

~~~powershell
Set-Location frontend
npm ci
npm test
npm run build
npm run static
npm run browser
Set-Location ..
.venv\Scripts\python -m pytest -q -p no:cacheprovider --basetemp=".venv/check-$([guid]::NewGuid())"
~~~

## Publication boundary and limitations

The candidate is the **contents of frontend/dist only**. Its 12 files comprise index.html, one JavaScript and one CSS bundle, seven Inter font files, demo.json and a one-row synthetic template.csv. The public inputs are restricted to those two fixtures. The checks verify permitted paths, template agreement, synthetic forecasts, aggregate policy values, absence of symlinks and common sensitive-content patterns. No private model artifact, raw dataset, credential, personal path or customer record was found. The complete repository, private model mount and local environment do not belong on Pages.

This verifies a local subpath equivalent, not a hosted deployment. Human accessibility checks, cross-browser coverage and redistribution/license review remain outstanding. Automated pattern checks are not a guarantee against arbitrary sensitive content in future builds. The model estimates delay probability. Severity inputs and intervention outcomes are assumptions. No observed treatment effect, currency savings or three-day recovery is claimed. The primary stress comparison still ties no action under CVaR.
