# Methodology

1. Validation: temporal and rolling-origin splits for all headline results.
   Random splits are computed only to quantify their overstatement (RQ1).
2. Uncertainty: split-conformal prediction with empirical coverage reported
   next to every interval claim; calibration error (ECE) and Brier score
   reported alongside discrimination (PR-AUC).
3. Shift: performance is reported separately for the injected disruption
   window and normal periods; PSI drift scores accompany feature drift claims.
4. Decisions: policies are compared in the transparent simulator
   (src/pisdr/simulator.py) against rule-based and oracle references;
   decision regret is the primary decision metric. Simulator parameters live
   in configs/config.yaml; sensitivity analysis varies them before any
   conclusion is drawn.
5. Honesty rules: real and synthetic results are never merged; simulated
   benefits are never described as real-world benefits; no causal claims are
   made from observational data; negative results are reported.
6. Reproducibility: every experiment runs from configs/config.yaml with a
   fixed seed; environment is pinned by requirements.txt.

## Findings on real data (Nov 26, 2026; reproduced Dec 5, 2026)
See reports/dataco_experiment_summary.md and reports/sensitivity_summary.md.
Headlines: H1's STRONG form not supported on DataCo - a small random-split
inflation IS measured (~0.022 PR-AUC, ~2.7% relative, vs the >=10%
hypothesized; negligible temporal drift, PSI <= 0.065, explains why it is
small); H2 rejected at lot level under threshold/set-membership policy
definitions (0/36 scenarios); the cost-minimizing oracle shows uncaptured
headroom in high-pressure scenarios. The scheduled-days rule never fires
on DataCo (max scheduled days 4 < rule threshold 7) and is reported as
equivalent to no-action there.

## Final-hardening addendum (Dec 5, 2026)
Methodology-relevant changes; everything else is in
FINAL_HARDENING_REPORT.md.
- Configuration is now genuinely authoritative: pisdr.config.load_config
  validates configs/config.yaml and every script reads seed, max_iter,
  conformal alpha, split fractions and policy/simulator parameters from
  it. Before: the loader existed but nothing called it and values were
  hardcoded in eight scripts. Behavior at the shipped config values is
  identical - all headline reruns reproduced exactly.
- Expected-cost decision policy (the redesign the sensitivity report
  specified): expedite iff p_late x effectiveness x E[avertable cost |
  late] > expedite_cost, with the expectation taken exactly over the
  simulator's delay distribution. On the unchanged 36-scenario lot grid
  it is the best active policy in 36/36 scenarios (mean regret $72,284
  vs $920,996 point prediction, $1,101,074 uncertainty-aware); regret
  remains > 0 in 20/36 scenarios, so the oracle headroom is narrowed,
  not closed. Pre-existing policies' grid numbers are unchanged.
- Intervention effectiveness is now an explicit simulator parameter
  (simulator.expedite_effectiveness, default 1.0 = the original v1
  assumption of a perfectly effective intervention). At 1.0 all outputs
  are identical to v1; lower values model interventions that sometimes
  fail, charging both the expedite fee and the residual stockout cost.
  No reported headline number uses effectiveness < 1 - it is a
  sensitivity knob, not a measured quantity.
- Model lifecycle: scripts/train_model.py trains the canonical pipeline
  and writes a versioned artifact (pisdr.artifact) that the API serves;
  training and inference share one feature contract
  (features.dataco_feature_frame). Before this pass the API expected an
  artifact no script produced, under a different (synthetic) schema.

## Improvement A - subgroup coverage audit (Nov 26, 2026)
See reports/coverage_audit_summary.md. Overall test coverage 0.896 hides
subgroup failure: Second Class shipping coverage 0.768 (confident and
wrong, 2.7% uncertain), p<0.3 risk band 0.594, while Standard Class
reaches 0.921 only via 77.3% both-class sets. Marginal conformal coverage
does not imply conditional coverage; group-conditional (Mondrian)
calibration is the motivated future phase.

Completion addendum (Dec 5, 2026): that phase has been run - see
reports/mondrian_summary.md. Mondrian calibration on the same split
repairs Second Class (0.768 -> 0.902) and the p<0.3 band (0.594 ->
0.890) at +1.5% to +3.1% overall mean set size, removes First Class
over-coverage (with a 6.5% empty-set side effect), and does NOT repair
Same Day (0.938 -> 0.882; within-group shift). H3, untested until now,
was also tested: reports/h3_summary.md - SUPPORTED (top-decile overlap
0.099 ex-ante / 0.180 realized, vs the <70% prediction).

## Improvements B-J (Nov 26, 2026)
See reports/improvements_summary.md for the consolidated results and
docs/04-causal-assessment.md for the Improvement G verdict (causal
claims not defensible on these data; none are made). Key additions:
data-quality stress tests (shipping-mode mislabels are the fragile
input), Gaussian-copula dependence-aware lot aggregation (rankings
unchanged), policy regret and value-of-information analysis (model
information has positive value in 7/36 scenarios), recovery-tail
simulation, permutation-importance stability (top drivers stable, the
rest is noise), severe-disruption testing (coverage holds by vagueness
while calibration degrades), and an Olist external replication
(coverage 0.960 - over-coverage at an 8.1% base rate).
