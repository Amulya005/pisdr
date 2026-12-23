# Numerical validation

Independent Python checks in tests/test_final_audit.py reconstruct synthetic risk, booking minute, deadlines, conditional delays, fees, caps and success directly from the formula and returned choices. They do not call the allocation routine for the arithmetic. Existing exact-solver tests separately compare small allocations with exhaustive enumeration.

For each attempt, multiply late probability by effective action success, then multiply by capped conditional days. The sum gives expected saved days. Expected failures equal attempts less the sum of joint probabilities. Net units equal five times saved days minus all fees and the penalty per failure. Zero effectiveness costs every fee and penalty. Break-even divides that fixed exposure by the full-scale gross benefit including avoided failure penalties. When no gross benefit is possible, break-even is undefined. Per-attempt recovery includes failures, with no average for zero attempts.

|Synthetic example|Attempts|Fees|Net units|Days total|Days per attempt|Net at half current effectiveness|
|---|---:|---:|---:|---:|---:|---:|
|[Normal](../docs/audit/scenarios/1-normal-operations.png)|7|35|11.960|9.992|1.4274|−15.020|
|[Limited budget](../docs/audit/scenarios/2-limited-budget.png)|3|12|3.596|3.382|1.1273|−5.702|
|[Severe](../docs/audit/scenarios/3-severe-shipment-delays.png)|7|35|22.000|12.000|1.7143|−10.000|
|[Reduced](../docs/audit/scenarios/4-reduced-effectiveness.png)|7|35|−15.020|4.996|0.7137|−28.510|
|[Premium outage](../docs/audit/scenarios/5-premium-carrier-outage.png)|7|35|−42.000|0|0|−42.000|
|[Capacity shortage](../docs/audit/scenarios/6-capacity-shortage.png)|3|15|3.808|4.048|1.3493|−7.096|
|[Expiring](../docs/audit/scenarios/7-expiring-windows.png)|6|24|5.892|6.558|1.0930|−12.054|
|[Conservative](../docs/audit/scenarios/8-excessive-conservatism.png)|0|0|0|0|Undefined|0|

Normal utilization is 35/36 or 97.22%. Normal break-even is 42/53.96 or 77.84%. At zero effectiveness the loss is 42. The reduced example already starts at 50%, so the halving test uses 25%. Replanning during outages excludes unavailable carriers. The conservative objective forgoes 1.36 simulated units compared with maximizing net value.

All eight fixtures and 14 boundary cases reconciled across 21 points each. Limits covered zero and maximum resources, zero and full success, asymmetric and total outages, zero and maximum penalties, immediate and scheduled decisions, expired windows and service prioritization. Invalid inputs and upload ceilings are covered by tests/test_product.py.

The six-hour table matched 72 policy/multiplier combinations and all 13 archived nominal interval rows, including the extra untuned prior in the interval source. Playwright compared the displayed totals with the API-backed fixtures and checked aggregate numeric fields in both export formats for all eight presets. It also reconciled six historical measures across every policy row. Rounding is for presentation only. This validates implementation consistency, not the research assumptions.
