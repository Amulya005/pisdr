# Interview guide

## 30 seconds

I built a decision dashboard for dispatch teams with limited recovery slots. It separates the probability of delay from the value of intervening. On historical arrival replays, a policy forecasting future opportunities earned slightly more simulated value than simple pacing, but uncertainty included losses. The experiment showed why I'd measure intervention effectiveness before recommending automated spending.

## 60 seconds

I started with 180,519 historical shipment lines. Multiple products often shared one order, so I evaluated decisions on grouped orders with chronological folds and label maturity gaps. Predicting delays alone missed severity. At equal capacity weighted ranking found 620 severe cases, but scheduled duration already found 608. I then studied irreversible spending. A dynamic program uses earlier days to estimate how much remaining capacity could be worth. It earned 54.8 more simulated units over 270 days than pacing, below the practical threshold and statistically inconclusive. When assumed success halved, both lost value. I built a React and FastAPI dashboard to show that trade-off and a files-only demo so people can review it without private models.

## Five-minute walkthrough

1. **Minute one, economics.** Show the normal Recovery planner timeline. The net rule retains two slots but only one unit by noon. Basic costs two. Margin retains 21 units. Explain why its later gains can disappear under a premium outage.
2. **Minute two, data.** Group by order, check consistent durations and timestamps, count cancelled orders at zero excess. Exclude identifiers, status and actual shipping days from predictors. Distinguish the optional saved line classifier from expanding order-level fits. Basket values need as-of verification. The Olist comparison uses a receipt target and cannot certify transfer.
3. **Minute three, prediction.** Compare schedule with logistic regression, forest and histogram boosting in the existing grid. Isotonic calibration slightly worsened mean Brier. New schedule-only RMSE of 0.894 days beat boosted calendar and basket at 0.901. Show schedule permutation dependence. Prediction-set ambiguity cannot quantify a carrier intervention's success.
4. **Minute four, allocation.** For each order compare skip, basic and premium. Net equals five times expected days minus fee minus expected failed-attempt penalty. Use one inventory table per close. Add remaining-resource value from up to 14 earlier days, trace back current actions and never revise them. Discuss the 7 by 25 state grid and linear work in orders times slots times budget. Compare against equal-budget pacing, greedy and hindsight. Paired block intervals cover zero.
5. **Minute five, delivery.** Show the break-even chart and failed-action costs. React calls FastAPI via Nginx at /api/simulate. /api/ready distinguishes optional prediction availability. Docker limits resources and mounts trusted local models read-only. Synthetic CI fixtures isolate inference tests. The static build uses reviewed examples without inference. Finish with a cluster pilot and privacy requirements.

## Hard questions

**Why does exact optimization lose?** Its objective assumes future resources have no value. In addition, even correct optimization of forecasts can be wrong under realized delays.

**Does the continuation table leak tomorrow?** Today's choices see only today's closed batch and earlier completed forecast tables. Each past suffix was jointly solved. This optimistic approximation can overvalue waiting. The evaluation oracle alone sees actual future durations.

**What is the strongest baseline?** Pacing at nominal efficacy among the eight specified competitors. No action is safer under adverse effectiveness. For severity use scheduled duration. The answer depends on the objective.

**Why not just use the neural or boosted model with the highest score?** A model must improve the action under shared limits. Within two-day schedules severe ranking improved in only one of three folds. A new booster would not provide treatment labels.

**How would you measure impact?** Randomize independent capacity pools, preserve eligibility and assignment, measure receipt delays and cost by intention to treat. A single treated delivery lacks an individual counterfactual.

**Can you recover three days?** The assumed premium cap and success give an upper expectation of 2.4 days even on ideal candidates. A 72-hour severe warning is also impossible at booking for the recorded two-day severe schedules.

**What would block launch?** Unverified action effects, mutable promises, shared-carrier interference, missing live authentication, operational monitoring and external validation. Local burst tests do not establish an SLA.

## Defensible resume bullets

- Built and tested a React, TypeScript and FastAPI shipment recovery simulator with constrained two-offer allocation, break-even analysis and an API-free demo.
- Evaluated sequential policies on 15,396 grouped orders using rolling forecasts and paired temporal resampling, documenting an inconclusive 54.8-unit simulated advantage over pacing.
- Compared schedule and boosted severity models with quantile loss, feature ablation and drift diagnostics, retaining the simpler reference.

[Evidence and commands](../reports/final_portfolio_assessment.md)
