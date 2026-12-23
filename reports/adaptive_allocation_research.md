# What does spending now displace?

## Dashboard diagnosis

The normal synthetic day starts with nine slots and 36 units. Net takes three premium actions by 06:00 and four more by noon. It earns 3.808 + 8.152 = 11.96. One unit remains, below the cheapest fee. The two-unit margin takes 1, 2, 2 and 1 attempts across the four closes. It gives up 4.36 units by noon, then earns 6.048 + 3.344 later, ending at 16.992. Service uses all nine slots by 06:00 and earns −8.864. It even saves fewer expected days (5.936 versus 9.992 for net). Each objective is optimized only inside a close. A high margin is an incidental reserve with no guarantee of better later arrivals.

## Decision rule

For an eligible order and action j the forecast is p × success_j × (5 × conditional capped days + 1) − fee_j − 1. The last unit penalizes unsuccessful attempts including on-time shipments. Daily research limits are six slots and 24 fee units. Basic costs 2, succeeds with assumed probability .6 and caps at one day. Premium costs 5, assumes .8, caps at three and requires 24 hours left. Closes round up to six hours from midnight with exact midnight handled immediately. No carry across days.

For each completed day and cutoff construct a 7 by 25 value table using only that day's later forecast opportunities at their original eligibility. Average up to 14 such tables from earlier days. Cold start at zero. At a close initialize V with this terminal table and update for each current order using

    V_new(s,b) = max(V(s,b), max_j [gain_j + V(s−1,b−fee_j)])

Trace back current offers only. Reprice after each batch. This is approximate dynamic programming with empirical stochastic look-ahead. Each historical scenario solves its suffix jointly, so the proxy can be optimistic about future flexibility. There is no online optimality theorem. Shadow subtracts the initial finite difference for each offer. Robust_future takes the pointwise minimum scenario value. Static withholds three slots and 12 units through noon. Paced releases cumulative resources proportional to clock time rounded up. Thin keeps every second historical opportunity and dense duplicates them. No actual same-day suffix or outcome enters decisions. Past price tables carry over fold boundaries without refitting to future labels.

## Matched historical results

|Policy|Nominal net units|Expected days|Severe caught|From 18:00|
|---|---:|---:|---:|---:|
|No action|0|0|0|0|
|Schedule|1610|1633.6|334|1|
|Sequential exact|1765.8|1653|327|6|
|Greedy per fee|1798.8|1651.2|325|6|
|Two-unit margin|815.6|696.8|184|28|
|Static reserve|1893.8|1674.8|341|36|
|Shadow|1867.8|1675.2|334|23|
|Paced|2025.4|1679.2|368|112|
|Worst continuation|2032.4|1756.6|382|31|
|Adaptive|2080.2|1784|392|58|
|Outcome-aware bound|6828|2748|928|164|

The outcome-aware solve knows delays and scenario probabilities, not success draws. It maximizes expected net, so its service columns are not service ceilings. Adaptive predicts 2326.39 units, spends 6241 (96.31%), uses 1586 slots (97.90%), expects 598.8 failed attempts and leaves 4747.8 units of hindsight regret. One shared random realization gives 1737 days and 1816 units. Worst nominal day is −13.2. Summed across closes, adaptive estimates 1584.27 units of displaced continuation. This diagnostic is repriced each time and must not be subtracted from savings. See [paired uncertainty](statistical_validation_final.md).

## Stress and decision

Adaptive nominal net falls to 2056.8 with thin demand forecasts and 1923.4 with dense forecasts. Keeping actions fixed gives −2873.4 at half success, −5811 in a premium outage, −433.8 with a joint week off every four weeks and −7827 at zero. Abstention beats both adaptive and paced in each stress. Truth is distinct from planning assumptions.

Synthetic streams draw Poisson(40) daily demand with early or reversed late batch weights (.55,.25,.1,.1), independent uniform risks .32–.94 and integer durations 1–3 conditional on delay. Shift switches halfway to late arrivals with three-day final-batch severity. Over 90 days each, adaptive versus paced earns 1749 vs 1256.8 early, 1671.6 vs 1355.8 late and 1902.4 vs 1357.4 under shift. The generator supplies correct conditional forecasts, so these favorable examples cannot establish transfer. Synthetic severity uses the same input as expected and schedule uses a constant prior.

Prefer pacing for simplicity and late coverage when nominal efficacy is credible. Use the adaptive solver for research. With unsupported efficacy avoid automatic spending. [All 320 cells](adaptive_allocation_benchmark.csv) report totals. ms measures cumulative decision time, prep_ms the shared cost of all three scenario libraries repeated per policy, displaced is blank where uncomputed. Reproduce with python scripts/adaptive.py from the root with the private DataCo input and single-threaded BLAS. The original aggregate reports are read-only.
