# Where PISDR fits

The relevant decision is which offer to fund now when orders arrive over time. The comparison below uses published methods as context. No external system was benchmarked on PISDR data.

|Published work|Existing capability and gap|Consequence for this study|
|---|---|---|
|[IEEE shipment delay prediction study](https://ieeexplore.ieee.org/document/11654793/)|The original classifier predicts late shipping. ETA, customer receipt and rescue success are distinct endpoints.|Use order-level severity, lead-time feasibility and a schedule comparator.|
|[Tang, Robust strategies for mitigating supply chain disruptions](https://www.anderson.ucla.edu/documents/areas/fac/dotm/bio/pdf_CT38.pdf)|Supply chain resilience includes sourcing and logistics alternatives. This tool considers just two hypothetical offers.|Treat fees, caps, time windows and outages as scenarios. No network resilience claim.|
|[Bertsimas and Kallus, From Predictive to Prescriptive Analytics](https://arxiv.org/abs/1402.5481)|A decision-specific objective can use conditional information. Here recovery is unobserved and counterfactual.|Separate delay labels, predictions and assumed effects. Measure policy value under shared constraints.|
|[Talluri and van Ryzin, An analysis of bid-price controls](https://business.columbia.edu/faculty/research/analysis-bid-price-controls-network-revenue-management)|Early acceptance displaces future demand. The existing net planner ignores continuation value.|Compare a state-dependent bundle price with nonlinear inventory value.|
|[Balseiro, Lu and Mirrokni, Dual Mirror Descent for Online Allocation Problems](https://arxiv.org/abs/2002.10421)|Online resource prices can adapt to consumption. Four closes, integer decisions and regime changes limit transferring guarantees.|Use explicit small inventory states and empirical prior days. No mirror descent or regret guarantee claimed.|
|[Bertsimas and Sim, The Price of Robustness](https://www.mit.edu/~dbertsim/papers/Robust%20Optimization/The%20price%20of%20Robustness.pdf)|Protection against unfavorable inputs can sacrifice return.|Distinguish existing joint efficacy maximin from worst historical continuation. Neither uncertainty set is estimated treatment risk.|

## What merits more work

The line-level artifact, rolling order models and synthetic dashboard have different populations. Conformal ambiguity and between-model variation cannot estimate intervention success. Historical line AP, severe ranking, Olist receipt prediction and within-schedule results are documented in [the audit](phase7_independent_audit.md), [within-schedule analysis](within_schedule_analysis.md) and [external comparison](external_validation.md). No new labels justify another broad classifier sweep. More risk screens would duplicate existing functionality. The gap worth testing is resource displacement, followed by causal measurement. See [protocol](../docs/adaptive_protocol.md), [replay](adaptive_allocation_research.md) and [pilot](operational_pilot_design.md).
