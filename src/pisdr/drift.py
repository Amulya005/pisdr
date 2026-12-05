"""Distribution-shift measurement: Population Stability Index (PSI) per
feature between a reference window and a current window. PSI < 0.1 is
conventionally 'no material shift', 0.1-0.25 moderate, > 0.25 large. These
thresholds are heuristics and are reported as such. PSI is a drift
INDICATOR, not proof of model degradation: it compares marginal feature
distributions only and says nothing about the outcome relationship.

Edge-case policy (hardened; previously these failed silently):
- NaN values are dropped from both samples (documented here; callers who
  need a missingness signal should measure it separately).
- Empty samples (after NaN removal) raise ValueError.
- A constant reference feature has no quantile spread: PSI is 0.0 when the
  actual sample is the same constant, and +inf when it is not (the
  distribution moved off a point mass - the largest possible shift).
- Duplicate quantile edges (low-cardinality features) are de-duplicated;
  if fewer than 2 bins remain, equal-width bins over the reference range
  are used instead.
"""
import numpy as np


def population_stability_index(expected, actual, bins=10):
    if bins < 2:
        raise ValueError("bins must be >= 2")
    e = np.asarray(expected, dtype=float)
    a = np.asarray(actual, dtype=float)
    e = e[np.isfinite(e)]
    a = a[np.isfinite(a)]
    if len(e) == 0 or len(a) == 0:
        raise ValueError("PSI needs non-empty samples (after dropping NaN)")
    if np.all(e == e[0]):
        return 0.0 if np.all(a == e[0]) else float("inf")
    edges = np.unique(np.quantile(e, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:  # too few distinct quantiles: equal-width fallback
        lo, hi = e.min(), e.max()
        edges = np.linspace(lo, hi, bins + 1)
    edges[0], edges[-1] = -np.inf, np.inf
    e_pct = np.histogram(e, bins=edges)[0] / len(e)
    a_pct = np.histogram(a, bins=edges)[0] / len(a)
    e_pct = np.clip(e_pct, 1e-4, None)
    a_pct = np.clip(a_pct, 1e-4, None)
    return float(np.sum((a_pct - e_pct) * np.log(a_pct / e_pct)))
