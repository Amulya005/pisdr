# H3 Test - Simulator Impact Ranking vs Classifier Risk Ranking (Dec 5, 2026)

Full table: reports/h3_overlap.csv. Script: scripts/run_h3_test.py.

H3 (docs/01-research-foundation.md): "The impact simulator's
top-decile high-impact shipments overlap the classifier's top-decile
risk list by <70%." Every prior report recorded H3 as untested. It is
tested here, on the untouched temporal test period (n = 45,133,
decile k = 4,514), with the same leakage-safe model as the main
experiment (trained on the train period only).

## Design decisions, stated before the numbers

- **Risk list**: test shipments ranked by the classifier's predicted
  late probability. The top decile is saturated - its threshold is
  p >= 0.9986, i.e. the model's most confident ~10%.
- **Impact list, primary (ex-ante)**: the simulator's
  expected_avertable_cost(units) under the config parameters - the
  expected stockout cost if the shipment is late, computable at
  booking time like the risk score, and the quantity the expected-cost
  policy multiplies by p. On DataCo this is a monotone function of
  Order Item Quantity, which takes only the values 1-5, so the impact
  ranking has five distinct scores.
- **Impact list, secondary (realized)**: avertable_cost from
  shipment_outcomes with the config seed - the simulated cost given
  the REALIZED outcome (the oracle's ranking quantity). Ex-post by
  construction and reported as a companion, not the verdict basis.
- **Tie handling is the measurement problem.** Both impact scores tie
  massively at the decile boundary (expected: 4,076 rows tied at the
  threshold value, 3,982 strictly above; realized: 2,700 tied, 2,887
  above). Any single top-k list would be an arbitrary selection from
  the tie block, and its overlap an artifact of row order. The headline
  statistic is therefore the EXACT expected overlap under uniform
  random tie-breaking of both lists (pisdr.evaluate.top_k_overlap),
  with a Wilson 95% CI (approximate: both lists derive from the same
  sample). The stable-order and threshold-inclusive variants are
  reported alongside; all three agree to within 0.004, so the verdict
  does not turn on tie handling.

## Results

| Impact definition | Overlap (expected) | 95% CI | Stable tie-break | Inclusive | Spearman(risk, impact) |
|---|---|---|---|---|---|
| Expected avertable cost (ex-ante, primary) | **0.099** | (0.090, 0.108) | 0.099 | 0.096 | -0.022 |
| Realized avertable cost (ex-post, secondary) | **0.180** | (0.169, 0.191) | 0.182 | 0.179 | +0.168 |

- The classifier's top-decile risk list and the simulator's
  top-decile impact list share about **one shipment in ten** (ex-ante)
  - nowhere near the 70% bound. Spearman correlation between predicted
  risk and expected impact across all 45,133 test shipments is
  **-0.022**: the risk ranking carries essentially no information
  about shipment impact. This is structural, not a modeling failure:
  predicted risk is driven by mode/region/timing features, while
  simulator impact is driven by shipment size (units 1-5) - and the
  model was never given a reason to rank big shipments first.
- The ex-post comparison is less stark but the same story: even
  knowing which shipments actually generated simulated cost, the
  risk list overlaps it by only 0.180.
- Operational consequence, in the simulator's own terms: the risk
  top-decile contains **18.0%** of the test period's total realized
  avertable cost. A triage process that works only the classifier's
  top-decile list leaves ~82% of the simulated avertable cost outside
  the list. (The realized-impact decile itself contains 76.9% of that
  cost; the ex-ante impact decile, 26.2% - expected impact alone is
  also a weak cost-targeting list, because most cost concentrates in
  realized, not expected, outcomes.)

## Verdict

**H3 SUPPORTED**, decisively and under both impact definitions
(0.099 ex-ante and 0.180 realized, against the <70% prediction; the
upper CI bound of the primary is 0.108). Impact ranking and risk
ranking identify almost disjoint shipment sets on DataCo. This is the
measurement behind the decision layer's design: it is why the
expected-cost policy (expedite iff p x E[avertable cost | late] >
expedite cost) combines the two rankings multiplicatively instead of
trusting either alone.

## Limitations

- "Impact" is the SIMULATOR's impact under its stated assumptions
  (constant demand, uniform delays, independence) - H3 compares two
  rankings inside the project's own machinery; it says nothing about
  real-world cost rankings, which no available dataset observes.
- The ex-ante impact ranking's coarseness (5 distinct values) is a
  DataCo property (Order Item Quantity 1-5); on data with richer
  shipment sizes the overlap statistic would be less tie-dominated,
  though the near-zero Spearman correlation suggests the divergence
  itself is not a tie artifact.
