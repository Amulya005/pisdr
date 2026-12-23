# Rolling experiments and ablations

Three consecutive 90-day evaluations begin June 4, September 2 and December 1 of 2016. Training expands from 25,515 to 30,627 to 35,754 orders. Each fold uses a later 60-day calibration block with seven-day gaps on both sides. The final evaluation ends February 28, 2017. Standardization of total basket units and amount and one-hot encoding of schedule, weekday, month, payment type, market, segment and shipping mode fit on training only. Unknown categories are ignored. Boosting uses 75 iterations without internal random validation, forest uses 80 trees. Neither LightGBM nor CatBoost was installed in the specified environment.

## Prediction

Unweighted means of default-threshold fold results in model_comparison.csv follow. Cost rows reuse predictions. Seconds are cumulative per estimator including evaluation through each row, excluding shared preprocessing. Avoid summing repeated rows.

|Any delay|Average precision|ROC-AUC|Brier|ECE|F1|
|---|---:|---:|---:|---:|---:|
|Logistic|0.8156|0.7409|0.1951|0.0185|0.6583|
|Forest|0.8158|0.7405|0.1944|0.0125|0.6583|
|Histogram boosting|0.8116|0.7358|0.1958|0.0182|0.6604|
|Boosting with isotonic calibration|0.7928|0.7349|0.1960|0.0226|0.6588|

Calibration created ties and worsened mean Brier and ECE. Forest led on Brier but captured only 56 severe cases when ranking by any-delay risk. Direct regression had MAE 0.7094 and RMSE 0.8988. Calibrated probability times positive-only regression had MAE 0.7085 and RMSE 0.9001. Neither dominates.

Minimizing FP + 3 FN over thresholds 0.01 through 1 on calibration gave boosted any-delay recall 0.9996 and precision 0.5482. That rule flags nearly everything. Severe recall improved from 0.1285 to 0.9719 with precision 0.3820 at the optimized threshold. The same calibration period supports isotonic fitting and threshold choice, so only subsequent outcomes evaluate them.

## Decision assumptions

Batch at midnight after booking day. Basic and premium require at least 0 and 24 remaining hours, cost 2 and 5 units, cap recovery at 1 and 3 days and succeed independently of duration with probabilities 0.6 and 0.8. Budget covers fees only, normally four units times rounded daily 10% slots. One option per order. Every failed attempt including cancellation or no delay costs one extra unit. Each residual day costs five. No observed quotes, rescue effects or monetary valuations exist here.

For probability p, success s and training mean m of capped positive days by schedule, predicted saved days are p s m. Expected net savings are five times this quantity less fee and (1 - p s). Dynamic programming maximizes total score within slots and budget. Balanced adds five more units per saved day. Service maximizes days alone. Robust subtracts one across-model probability standard deviation times s(5m+1), a heuristic. Greedy takes positive net per fee in descending order. Simple rankings take premium first where feasible then basic. Schedule_cost uses training schedule frequencies in the same optimizer. Conditional ranks by severity given delay. Direct ranks unconditional expected excess.

## Removing components and changing assumptions

|Policy|Spend|Mean simulated days, total|Mean simulated cost|
|---|---:|---:|---:|
|Cost optimum under forecasts|6452|1851.4|65968.0|
|Balanced|6502|1864.8|65956.4|
|Service|6537|1870.0|65961.4|
|Basic only|2918|861.0|67376.0|
|Ignore failure surcharge when planning|6481|1856.2|65977.4|
|Raw boosted probability|6477|1816.8|66179.4|
|Disagreement penalty|6434|1835.2|66020.2|

The cost optimizer minimizes forecast cost. Realized rankings can reverse. Neither the uncertainty penalty nor calibration has a clear cost advantage in paired intervals. At two and five fee units per slot, the cost policy saves 957.0 and 2,233.2 simulated days at costs 66,994.4 and 65,504.2. Changing capacity to 5% or 20% yields 967.6 or 3,364.0 days with proportional funding. Halving true success while retaining original forecasts raises cost to 71,091 versus 68,165 without action. Even at nominal success, delaying 24 hours costs 68,187.2.

In recovery_policy_comparison.csv, forecast_days and expected_cost use common calibrated forecasts, with uncapped positive schedule means for baseline loss. Simulated_days and simulated_cost use one shared seed-42 uniform per order for all policies. Mean_sim columns integrate success analytically conditional on historical excess. Regret compares this cost to the constrained cost oracle observing excess before choosing but unable to foresee random success. Service_ceiling solves a separate hindsight days objective. Precision and recall refer to any delay, suffix 3 to severe. Empty selections have undefined precision. Hindsight forecasts are retrospective diagnostics only.
