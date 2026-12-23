# What the comparison supports

A team with limited review slots can waste them on highly predictable one-day overruns. In this file no one-day schedule exceeded its plan by more than one day. Weighted review prioritizes expected exposure. An intervention planner must additionally choose an affordable action before the window closes.

The inspected artifact's risk screen found 111 severe orders versus 837 weighted. In a separate rolling comparison with refitted order models, weighted caught 620 versus 83 risk and 608 schedule at equal capacity. That small lead over schedule limits claims about the need for complex prediction.

## Same operational constraints on 15,396 rolling orders

|Policy|Severe selected|Total simulated days saved in expectation|Total simulated cost in expectation|
|---|---:|---:|---:|
|No action|0|0|68165.0|
|FIFO|152|997.0|70579.6|
|Risk|83|1140.6|67001.8|
|Weighted|597|1772.6|66495.2|
|Schedule with cost optimization|416|1791.0|66369.4|
|Greedy net per fee|423|1836.6|66012.4|
|Exact expected cost|432|1851.4|65968.0|
|Balanced|441|1864.8|65956.4|
|Hindsight cost oracle|893|2798.8|61162.2|

Exact optimization gave up severe captures relative to weighted while reducing simulated cost by 527.2. It saved 1,033.8 versus risk (95% interval 725.7 to 1,360.0) and 401.4 versus schedule optimization (121.6 to 673.6). Greedy is the strongest independent cost baseline. Its 44.4 disadvantage has an interval from -23.8 to 113.4. It beat exact planning in the first fold. Balanced had the lowest feasible mean cost in this run, but its difference from cost optimization also spans zero.

See paired.csv for policy minus expected_cost totals from 3,000 matched calendar-week bootstrap replicates. Whole weeks preserve within-week dependence. Unequal edge weeks, cross-week dependence, multiple comparisons and fixed fitted models limit interpretation. Intervals omit uncertainty in the intervention assumptions. Fold totals are in policy_folds.csv.

## Interview wording

"I reproduced the historical classifier, evaluated orders chronologically and built a budget-constrained planner. Accounting for severity substantially improved severe-case discovery over risk alone. In a matched simulation the planner reduced cost versus risk, but a simple greedy policy was competitive and weaker interventions erased the savings."

Do not claim proven delivery recovery, guaranteed savings, unique market advantage or superiority to commercial systems. A prospective test needs real decision timestamps, independent promises, eligibility and quotes, randomized assignment among eligible orders, recorded failures and follow-up through final delivery. Freeze the policy before collecting a new evaluation period.
