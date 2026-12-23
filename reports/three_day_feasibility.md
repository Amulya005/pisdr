# Three different three-day goals

## Detect at least three excess shipping days

Across 15,396 rolling orders, 1,138 meet this target. At 1,654 daily review slots combined, risk caught 83, schedule 608, direct severe classification 609, direct regression 613 and weighted ranking 620 (37.48% precision, 54.48% recall). The exact daily upper bound is the sum of min(slots, severe count) over days, or 1,065. See review_capacity.csv where excess is hindsight. The severe model's high ROC-AUC of 0.9351 coexists with average precision 0.3781. Separating schedules is much easier than ordering cases within a schedule.

## Warn 72 hours before the scheduled deadline

Use order timestamp plus scheduled days as a proxy. Booking is the earliest possible signal here. Across the full history all 4,908 severe orders have two-day schedules. A four-day schedule can have at most two excess integer days with observed shipping durations up to six. Of 9,213 rolling orders allowing 72 hours at booking, zero were severe. The upper bound on severe recall at that lead time is zero in this dataset. Shortening the lead time to 48 hours makes every severe case eligible at booking, though waiting for the nightly batch loses that opportunity for most. No independent promised delivery timestamp or pre-booking signals validate a customer-facing warning.

## Recover an average of three days

For a fixed full quota k each day, sort observed nonnegative excess descending and sum the first k, including failures and cancellations. Divide pooled totals by pooled slots. With a cap, replace excess by min(excess, cap). These relaxed upper bounds assume perfect foresight, free success and unlimited time.

|Daily fraction|Slots|Uncapped days per slot|Three-day cap|
|---|---:|---:|---:|
|5%|852|3.4812|2.8662|
|10%|1654|2.9909|2.6433|
|20%|3202|2.4825|2.3029|

The original inspected test at 10% reached 3.0124 uncapped in hindsight and 2.6585 capped. None of these are treatment estimates. Skipping slots changes the denominator. Even then, expected days per attempted action cannot exceed max(success times cap) = 2.4 under the simulated offers. Three realized days on average with these caps requires every attempt to save three.

With actual daily constraints and assumed probabilities, the rolling 10% service oracle reaches 2,798.8 expected days total. The cost policy reaches 1,851.4 across 1,597 attempts including zero recoveries (1.1593 per attempt). Waiting 12 or 24 extra hours drops totals to 1,635 or 82.8. The corresponding hindsight service ceilings are 2,536.4 and 2,070. Waiting 24 hours closes the premium window on nearly all two-day bookings. No evidence supports three days recovered on average.
