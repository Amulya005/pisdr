# Statistical interpretation

The [pre-run criteria](../docs/adaptive_protocol.md) are exploratory. Neither the DataCo periods nor the dashboard example were unseen. Differences pair the same booking days across policies with the same eligibility, fees and success assumptions. The primary target integrates over assumed success conditional on observed delay. It does not estimate a treatment effect.

The strongest primary comparator at nominal success is paced. Adaptive minus paced totals +54.8 units or +0.203 per day. Fold differences are −12.8, −28 and +95.6. For each bootstrap draw resample circular blocks of consecutive paired differences independently inside each 90-day fold and trim to length. Reuse indices across contrasts. Seed 712, 10,000 draws, two-sided percentile tails .025/8 for eight comparisons give approximate family-wise 95% coverage under block resampling assumptions.

|Block days|Adjusted low|Adjusted high|
|---:|---:|---:|
|3|−247.50|369.15|
|7|−258.45|355.51|
|14|−224.60|332.35|

Neither the one-unit-per-day materiality rule nor simultaneous superiority passed. Versus sequential, +314.4 has adjusted limits −59.55 to 671.06. Versus schedule, +470.2 has limits 84.60 to 837.30. Selecting only the latter would overstate usefulness. See [all contrasts](adaptive_intervals.csv). Forecast histories overlap, circular joins are artificial, models were held fixed and 14 days may still be short. Intervals omit outcome revision, estimation of efficacy, and future regime change. Secondary stress tests are descriptive. Uniform draws are shared across policies for each order, with a common daily draw under clustered failure. A single draw is illustrative.

## Model and dashboard audit

The [prior model grid](model_comparison.csv) already tests logistic, forest, histogram boosting, severe classification and calibration. [Prior policy evaluation](recovery_policy_comparison.csv) includes direct and conditional variants. The new [severity monitor](advanced_model_comparison.csv) measures unconditional excess including zero, distinct from conditional duration when late. Three expanding origins reuse order grouping and two seven-day embargoes. Final basket units, payment values, schedule and calendar are assumed known at booking. No actual duration, fulfillment timestamp, final status or identifier is a predictor. Cancellations score zero, with uncertain finalization lag. Use an immutable as-of snapshot and monitor label maturity before operational reuse.

Equal-fold mean RMSE in days was 0.89432 schedule, 0.90002 adding basket fields with boosting and 0.90062 with calendar too. Mean 90th percentile pinball losses were 0.12928, 0.14644 and 0.14374. The higher empirical schedule quantile covered 100% on this discrete target, so it is conservative. Calendar boosting covered 95.11%. No calibrated individual interval follows. Read RMSE for mean forecasts and pinball and coverage for quantiles. Permuting schedule increased full-model MSE by 0.55111 on average over five permutations per fold, versus 0.00173 for units. Dependence limits attribution. Schedule total variation drift (half L1) was .00328, .00543 and .00841. Track these metrics on matured cohorts alongside existing Brier diagnostics before any refit. No streaming alarm is running.

Schedule beats the new complex models. Another booster or SHAP would not resolve unavailable action labels. CatBoost and LightGBM were not added. Keep the saved line model separate and user-supplied positive duration explicit. Reproduce with python scripts/severity_monitor.py and python scripts/adaptive.py. Tests in test_continuation.py independently enumerate small terminal problems and match six archived baselines. test_final_audit.py reconstructs all eight synthetic financial outcomes and historical comparison rows. The timeline reconciles to the same decisions and resource balances. These checks verify calculations, not efficacy.
