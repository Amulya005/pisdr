# Incremental value beyond scheduled duration

Three 90-day evaluation blocks begin 2016-06-04, 2016-09-02 and 2016-12-01. The expanding training period ends eight dates before a 60-day calibration block, which in turn ends eight dates before evaluation. Seven complete embargo days exceed recorded shipping times. Cancellation update latency remains unknown. Each order enters once per evaluation. Historical final basket and schedule are assumed available at booking.

The phase7 partitions helper is reused. Since the old tables contain no individual predictions, the runner rebuilds just the necessary forecasts. Training-only scaling and one-hot encoding use basket amount, units, schedule, weekday, month, payment type, market, segment and mode. Boosted late probabilities receive isotonic calibration. A separate severe classifier estimates three-day risk. Direct capped regressors provide a decision ablation. No external booster was installed in the existing environment. LightGBM and CatBoost were not benchmarked and have no demonstrated advantage here.

Across 15,396 orders the training schedule prior scored 0.196214 Brier versus 0.196001 for calibrated boosting, an absolute reduction about 0.000213. Performance varied by schedule. Zero-day Brier worsened in every fold. One-day Brier improved in two. See within_schedule.csv.

All 1,138 severe cases fell within the two-day group. For other schedules severe AP is undefined. Within two days the schedule score is tied, so its average precision equals prevalence.

|Origin|Orders|Schedule AP|Boosted AP|Schedule late Brier|Boosted late Brier|
|---|---:|---:|---:|---:|---:|
|June|1007|0.37537|0.37248|0.18367|0.18249|
|September|1014|0.38462|0.39301|0.18232|0.17936|
|December|955|0.38743|0.36889|0.17337|0.17654|

There is no consistent within-group severe ranking improvement. Separating schedules alone can make global ranking appear strong.

For the schedule decision baseline, calibration replay maximized nominal simulated savings over planning factors 0.5, 0.75, 1 and 1.25. Every fold chose 1, equaling the untuned prior. Holding windows, optimizer and conditional severity fixed, ML added 155.8 nominal units (paired 95% interval -19.21 to 320.01). It selected 327 severe cases versus 334 for schedule. Forecasting capped days directly yielded 1,600.8 versus 1,610 for schedule. Neither result warrants additional model complexity. These are exploratory comparisons on already inspected history.
