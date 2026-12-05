# Mondrian (Group-Conditional) Conformal Audit (Dec 5, 2026)

Full table: reports/mondrian_audit.csv. Script:
scripts/run_mondrian_audit.py.

This is the remedy phase the Improvement A audit defined and
deliberately did not implement ("The defined remedy for a future phase
is group-conditional (Mondrian) conformal calibration"). Method: the
IDENTICAL pipeline as the pooled audit - same temporal split, same
model, thresholds calibrated on the calibration period only - except
each group gets its own threshold from its own calibration scores
(pisdr.uncertainty.mondrian_thresholds, same finite-sample rank method
as the pooled path). Pooled numbers below reproduce the Improvement A
audit exactly (Second Class 0.768, p<0.3 band 0.594, overall 0.896),
which validates the comparison. Small-group policy: groups below 50
calibration rows would fall back to the pooled threshold; no group in
either dimension is near that floor (smallest: p<0.3 band, 424).
Nominal 0.90 throughout; evaluation on the same untouched test period
(n = 45,133). Mondrian's per-group statement rests on within-group
exchangeability between calibration and test - the Same Day result
below is what its failure looks like.

## Shipping Mode - the headline failure is repaired, at a price

| Group | n | Pooled | Mondrian | Set size pooled -> Mondrian | q (cal n) |
|---|---|---|---|---|---|
| Second Class | 8,805 | 0.768 (0.759, 0.777) | **0.902 (0.896, 0.908)** | 1.03 -> 1.52 | 0.786 (6,913) |
| First Class | 6,960 | 0.950 (0.945, 0.955) | 0.894 (0.887, 0.902) | 1.02 -> 0.94 | 0.181 (5,518) |
| Standard Class | 26,950 | 0.921 (0.917, 0.924) | 0.902 (0.898, 0.905) | 1.77 -> 1.72 | 0.633 (21,695) |
| Same Day | 2,418 | 0.938 (0.928, 0.947) | 0.882 (0.869, 0.895) | 1.88 -> 1.76 | 0.608 (1,978) |
| Overall | 45,133 | 0.896 | 0.900 (0.897, 0.902) | 1.52 -> 1.56 | - |

- **Second Class: fixed.** Coverage 0.768 -> 0.902, gap -0.132 ->
  +0.002, CI now includes the nominal level. The cost is exactly where
  the audit said the failure lived: the group's sets stop pretending
  to be confident - mean set size 1.03 -> 1.52, "uncertain" (both-class)
  share 2.7% -> 52.2%. An uncertainty-aware policy keyed on set
  membership would now flag half of Second Class instead of missing
  it almost entirely.
- **First Class: over-coverage removed** (0.950 -> 0.894, CI includes
  0.90) with SMALLER sets (1.02 -> 0.94) - but its tight threshold
  (q = 0.181) produces 6.5% EMPTY sets, the overconfident/anomalous
  flag. Coverage is right; a policy layer must still handle the empty
  sets explicitly, as the pooled design already requires.
- **Same Day: NOT repaired - it gets worse** (0.938 -> 0.882, CI still
  excludes 0.90, gap -0.018). Its own calibration scores support a
  LOWER threshold than pooled (0.608 < 0.644), and its test-period
  scores drifted up relative to its calibration period, so the group
  under-covers. This is the honest limit of the method: Mondrian
  enforces per-group coverage only insofar as within-group
  exchangeability between calibration and test holds, and for Same Day
  it measurably does not. Reported, not smoothed over.
- Overall cost: mean set size 1.516 -> 1.563 (+3.1%), overall empty
  sets 0% -> 1.0% (the First Class effect).

## Risk bands - the confident tails are repaired

| Band | n | Pooled | Mondrian | Set size pooled -> Mondrian | q (cal n) |
|---|---|---|---|---|---|
| p<0.3 | 490 | 0.594 (0.550, 0.637) | **0.890 (0.859, 0.915)** | 1.00 -> 1.76 | 0.727 (424) |
| 0.3-0.5 | 28,285 | 0.926 (0.923, 0.929) | 0.900 (0.896, 0.903) | 1.79 -> 1.72 | 0.629 (22,800) |
| 0.5-0.7 | 1,957 | 0.819 (0.801, 0.836) | 0.915 (0.902, 0.927) | 1.48 -> 1.74 | 0.677 (1,587) |
| p>=0.7 | 14,401 | 0.858 (0.852, 0.864) | 0.896 (0.891, 0.901) | 1.00 -> 1.15 | 0.767 (11,293) |
| Overall | 45,133 | 0.896 | 0.899 (0.896, 0.902) | 1.52 -> 1.54 | - |

(Bands are a function of the model's own score, so membership is known
at prediction time for calibration and test rows alike - a legitimate
Mondrian grouping.)

- **p<0.3: fixed.** The audit's worst number (0.594 - "when the model
  says confidently not late, it is wrong 41% of the time") rises to
  0.890 with a CI that includes 0.90, paid for by set size 1.00 ->
  1.76: three quarters of the band is now honestly "uncertain" instead
  of confidently wrong. The band is small (test n = 490, cal n = 424),
  so the CI is wide; the point estimate sits 0.010 below nominal.
- 0.5-0.7 slightly OVER-covers (0.915, CI excludes 0.90 on the high
  side) - the coarse granularity of a 1,587-row calibration set plus
  conservative rank rounding; a deviation of +0.015, reported as is.
- Overall cost: mean set size 1.516 -> 1.538 (+1.5%).

## Verdict

Mondrian calibration does what the audit predicted for the two
failures that motivated it: Second Class (0.768 -> 0.902) and the
low-risk band (0.594 -> 0.890) both land on the nominal level, and the
symmetric over-coverage (First Class, mid bands) is pulled back to
nominal - all at a modest overall set-size cost (+1.5% to +3.1%
depending on the grouping). It is not a universal repair: Same Day
shipping retains a real, smaller under-coverage (-0.018) because its
within-group distribution shifted between calibration and test, and
First Class trades coverage accuracy for a 6.5% empty-set rate. Both
residual issues are properties of the data and the method's
assumptions, and both are stated here rather than averaged away.
