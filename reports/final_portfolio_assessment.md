# Independent portfolio assessment

**Recommendation.** Use the project as an exploratory decision-support case study. The best evidence is the practical limitation it reveals. A conservative threshold wins the illustrative dashboard example but loses on historical replay. Adaptive forecasting did not clear the prespecified bar over pacing. No data here identifies the causal value of rescue.

|Area|Starting point and change|Evidence and limit|
|---|---|---|
|1. Research framing|Existing risk analysis extended to resource prices and irreversible dispatch.|[Literature review](advanced_gap_analysis.md) identifies applicable approaches. No industry novelty or commercial comparison.|
|2. Allocation|Sequential optimization and pacing extended with empirical continuation and marginal prices.|[320 comparisons](adaptive_allocation_benchmark.csv) across four streams. Adaptive gains 54.8 over pacing at nominal efficacy, but loses 2873.4 versus no action at half efficacy. Research only.|
|3. ML|Prior line and order evidence extended with quantile forecasts, feature permutation, ablation and offline drift.|[Order monitor](advanced_model_comparison.csv) favors schedule, mean RMSE 0.894 versus 0.901. No learned severity promotion or live drift alerting.|
|4. Service|Separated detection, 72-hour warning and actual rescue. Added fixed-resource bound and pilot design.|[Feasibility](three_day_final_assessment.md) limits modeled recovery to 1.8 expected days per available slot. [Randomization](operational_pilot_design.md) needs new data.|
|5. Statistics|Earlier paired evidence extended to a predefined family of eight comparisons.|[Intervals](statistical_validation_final.md) include zero against pacing for all three block lengths. Already inspected periods remain exploratory.|
|6. Product|Existing dashboard extended with resource timelines, alternative decisions and an offline drift explanation.|[Preview](../docs/screenshots/intraday-planner.png) shows margin retains 21 units by noon versus one. Research policies are not live recommendations.|
|7. Engineering|Existing validation and containers extended with correlation IDs, bounded proxy rate and burst measurement.|[Load report](production_engineering_review.md) records zero errors on 64 measured requests. Live access controls, sustained testing and model governance remain open.|
|8. CI and static demo|Previous Chromium coverage extended across browser engines, dependency verification and responsive regression.|The static demo uses synthetic examples and aggregates. Hosted workflow execution remains unverified. Both publication gates remain disabled.|
|9. Communication|README expanded with a decision flow, benchmark, baseline and responsible use.|[Hiring case](../docs/technical_case_study.md) and [interview guide](../docs/interview_preparation.md) distinguish measured history and simulated effects. No claims about realized savings.|

## Reproduction

Use [README](../README.md) for locked installs, builds, model-free browser tests and unit checks. With approved local data, set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1, then run python scripts/adaptive.py and python scripts/severity_monitor.py. Rebuild public fixtures with python scripts/product_demo.py. Run python scripts/portfolio_load.py against the local Compose stack only. See [protocol](../docs/adaptive_protocol.md) and [implementation](adaptive_allocation_research.md) for exact comparisons.

Before sharing source publicly, review previously tracked lot-level outputs and logs in Git history. The [candidate inventory](staging_inventory.md) excludes them. Do not distribute raw data or private model files. The separate static artifact is restricted to frontend/dist. No staging, commit, push or public deployment.

## Final local verification

|Check|Result|
|---|---|
|Python|208 passed in the working tree and 208 passed in the isolated inventory copy. Includes the 130 six-hour reconciliation records. One Starlette dependency deprecation warning per run.|
|React|10 passed|
|Playwright|Eight scenarios per engine passed in Chromium (12.6 s), Firefox (23.8 s) and WebKit (20.4 s). Coverage includes the files-only /pisdr/ route, keyboard skip, axe, responsive labels, model fixtures and error recovery.|
|Build|TypeScript, production, static, six notices, pip check, npm runtime dependency tree and actionlint passed. An npm install-script advisory for esbuild remains.|
|Review copy|202 source, evidence and documentation files. Fresh offline npm install from cache and static build using the existing Python environment. No raw data or models required.|
|Local dashboard|Both containers healthy at 127.0.0.1:4180. Checked the planner at 1440, 1366, 820 and 390 CSS pixels with no page-level overflow.|

The 24 browser executions cover eight shared cases. Local Windows validation used the existing Python 3.13 environment and Node 26. CI targets Ubuntu, Python 3.12 and Node 24. Browser engines are Playwright builds. Manual screen-reader validation, physical devices and native browser zoom are still outstanding. Earlier publication reports are historical snapshots.
