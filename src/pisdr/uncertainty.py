"""Uncertainty quantification: split-conformal prediction with the standard
finite-sample correction, calibrated ONLY on a dedicated calibration period
(never on the test period - see splits.temporal_train_cal_test).

Coverage honesty (docs/03): split-conformal's 1-alpha coverage guarantee
rests on exchangeability between calibration and test data. This project
deliberately studies temporal shift, under which exchangeability can fail -
so the project reports EMPIRICAL coverage on the future test period and its
degradation under shift, and never claims a formal guarantee under drift.

Prediction-set edge cases, all surfaced explicitly:
- both classes in set  -> genuinely uncertain; the policy layer may act.
- exactly one class    -> confident prediction.
- EMPTY set            -> the model confidently excluded BOTH classes; this
  signals an overconfident/anomalous case and is flagged separately, never
  silently treated as a normal prediction.

Mondrian (group-conditional) conformal - mondrian_thresholds and friends -
calibrates a SEPARATE threshold per group on that group's calibration
scores only. Its coverage statement is per-group and rests on
exchangeability WITHIN each group between calibration and test - a weaker
requirement than pooled exchangeability across groups, but the same
temporal-shift caveat applies inside every group, so empirical per-group
coverage is still what gets reported, never a guarantee under drift.
Small-group policy is explicit in mondrian_thresholds: groups with too
little calibration data fall back to the pooled threshold rather than
pretending a handful of scores can pin a 90% quantile.
"""
import numpy as np


def _validate_probs(probs, name="probs"):
    arr = np.asarray(probs, dtype=float)
    if arr.size == 0:
        raise ValueError(f"{name} must not be empty")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must be finite (no NaN or inf)")
    if arr.min() < 0.0 or arr.max() > 1.0:
        raise ValueError(f"{name} must be probabilities in [0, 1]")
    return arr


def _validate_labels(labels, n):
    arr = np.asarray(labels, dtype=int)
    if len(arr) != n:
        raise ValueError("probs and labels must have the same length")
    if not set(np.unique(arr)) <= {0, 1}:
        raise ValueError("labels must be binary (0/1)")
    return arr


def conformal_threshold(cal_probs, cal_labels, alpha=0.10):
    """Finite-sample corrected split-conformal quantile: the
    ceil((n+1)(1-alpha))-th smallest nonconformity score. Scores:
    1 - p(true class). Standard convention: if the required rank exceeds
    the calibration sample size n, the threshold is INFINITE (every
    prediction set includes both classes) - clipping the rank to n would
    silently under-cover, so it is never done."""
    cal_probs = _validate_probs(cal_probs, "cal_probs")
    cal_labels = _validate_labels(cal_labels, len(cal_probs))
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be in (0, 1)")
    scores = np.where(cal_labels == 1, 1 - cal_probs, cal_probs)
    n = len(scores)
    rank = int(np.ceil((n + 1) * (1 - alpha)))
    if rank > n:
        return float("inf")
    return float(np.sort(scores)[max(rank, 1) - 1])


def prediction_sets(probs, q):
    """Returns (include_positive, include_negative) boolean arrays. Class c
    is included when its nonconformity score 1 - p(c) is <= q. q may be
    +inf (the small-calibration convention: every set includes both
    classes) but not NaN or negative."""
    probs = _validate_probs(probs)
    if np.isnan(q) or q < 0:
        raise ValueError("conformal threshold q must be >= 0 (or +inf)")
    return (1 - probs) <= q, probs <= q


def classify_sets(probs, q):
    """Per-case set type: 'uncertain' (both), 'confident' (one),
    'empty' (none - overconfident/anomalous)."""
    inc_pos, inc_neg = prediction_sets(probs, q)
    both = inc_pos & inc_neg
    empty = ~inc_pos & ~inc_neg
    out = np.where(both, "uncertain", np.where(empty, "empty", "confident"))
    return out


def empirical_coverage(probs, labels, q):
    """Fraction of cases whose TRUE class is inside the prediction set."""
    probs = _validate_probs(probs)
    labels = _validate_labels(labels, len(probs))
    inc_pos, inc_neg = prediction_sets(probs, q)
    covered = np.where(labels == 1, inc_pos, inc_neg)
    return float(covered.mean())


def wilson_interval(successes, n, z=1.96):
    """Wilson score interval for a binomial proportion (coverage CIs).
    Better behaved than the normal approximation at small n or extreme p."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return (max(0.0, centre - half), min(1.0, centre + half))


def coverage_by_group(frame, group_col, probs, labels, q, nominal=0.90):
    """Per-group conformal reliability table (Improvement A): empirical
    coverage with a Wilson 95% CI, coverage gap vs nominal, mean
    prediction-set size, and the uncertain/empty shares. Overall coverage
    can hide weak subgroups; this table is how that gets checked."""
    import pandas as pd
    include_pos, include_neg = prediction_sets(probs, q)
    labels = np.asarray(labels, dtype=int)
    covered = np.where(labels == 1, include_pos, include_neg)
    set_size = include_pos.astype(int) + include_neg.astype(int)
    work = pd.DataFrame({
        "group": np.asarray(frame[group_col]), "covered": covered,
        "set_size": set_size})
    rows = []
    for name, g in work.groupby("group"):
        n = len(g)
        cov = float(g["covered"].mean())
        lo, hi = wilson_interval(int(g["covered"].sum()), n)
        rows.append({
            "group": name, "n": n, "coverage": round(cov, 4),
            "nominal": nominal, "gap": round(cov - nominal, 4),
            "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
            "ci_excludes_nominal": bool(lo > nominal or hi < nominal),
            "mean_set_size": round(float(g["set_size"].mean()), 3),
            "pct_uncertain": round(float((g["set_size"] == 2).mean()), 4),
            "pct_empty": round(float((g["set_size"] == 0).mean()), 4),
        })
    return pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)


# --- Mondrian (group-conditional) conformal --------------------------------
# Motivated by the Improvement A audit (reports/coverage_audit_summary.md):
# the pooled threshold delivered MARGINAL coverage only - Second Class
# shipping sat at 0.768 against the 0.90 nominal while First Class
# over-covered at 0.950. Mondrian calibration gives each group its own
# threshold from its own calibration scores.

def mondrian_thresholds(cal_probs, cal_labels, cal_groups, alpha=0.10,
                        min_cal_size=50):
    """Per-group split-conformal thresholds with an explicit small-group
    policy. Returns (thresholds, pooled_q, info):

    - thresholds: {group: q} for groups calibrated on their OWN scores.
      The quantile method is exactly conformal_threshold's (same
      finite-sample rank, same +inf convention when the required rank
      exceeds the group size - never clipped).
    - pooled_q: the ordinary pooled threshold over all calibration rows.
    - info: DataFrame with one row per calibration group - group, cal_n,
      q_used (the threshold that group will actually be scored with),
      source: 'group' or 'pooled_fallback'.

    Small-group policy (a choice, stated rather than silent): a group is
    own-calibrated only when it contributes at least min_cal_size
    calibration points. Below that, a per-group 1-alpha quantile is
    pinned by a handful of order statistics - at n points the achievable
    coverage levels are multiples of 1/(n+1), and a single new score can
    swing the threshold between adjacent order statistics - so the group
    falls back to the pooled threshold and is flagged in info. Groups
    that appear at prediction time but never in calibration are not in
    thresholds at all; mondrian_prediction_sets scores them with
    pooled_q (the only defensible default: no group evidence exists)."""
    cal_probs = _validate_probs(cal_probs, "cal_probs")
    cal_labels = _validate_labels(cal_labels, len(cal_probs))
    groups = np.asarray(cal_groups, dtype=object)
    if len(groups) != len(cal_probs):
        raise ValueError("cal_groups must have the same length as cal_probs")
    if not isinstance(min_cal_size, (int, np.integer)) or min_cal_size < 1:
        raise ValueError("min_cal_size must be a positive int")
    import pandas as pd
    pooled_q = conformal_threshold(cal_probs, cal_labels, alpha=alpha)
    thresholds, rows = {}, []
    for name in pd.unique(groups):
        mask = groups == name
        n = int(mask.sum())
        if n >= min_cal_size:
            q = conformal_threshold(cal_probs[mask], cal_labels[mask],
                                    alpha=alpha)
            thresholds[name] = q
            rows.append({"group": name, "cal_n": n, "q_used": q,
                         "source": "group"})
        else:
            rows.append({"group": name, "cal_n": n, "q_used": pooled_q,
                         "source": "pooled_fallback"})
    info = pd.DataFrame(rows).sort_values("cal_n", ascending=False)
    return thresholds, pooled_q, info.reset_index(drop=True)


def _row_thresholds(groups, thresholds, pooled_q):
    """Per-row threshold lookup: a row's group threshold, or pooled_q for
    fallback and never-calibrated groups. Validates every threshold."""
    if np.isnan(pooled_q) or pooled_q < 0:
        raise ValueError("pooled threshold must be >= 0 (or +inf)")
    for g, q in thresholds.items():
        if np.isnan(q) or q < 0:
            raise ValueError(f"threshold for group {g!r} must be >= 0 (or +inf)")
    return np.array([thresholds.get(g, pooled_q) for g in groups],
                    dtype=float)


def mondrian_prediction_sets(probs, groups, thresholds, pooled_q):
    """Prediction sets under per-group thresholds: class c is included
    when its nonconformity score 1 - p(c) is <= the row's group threshold
    (pooled_q for groups without their own). Returns (include_positive,
    include_negative) boolean arrays, like prediction_sets."""
    probs = _validate_probs(probs)
    groups = np.asarray(groups, dtype=object)
    if len(groups) != len(probs):
        raise ValueError("groups must have the same length as probs")
    q_row = _row_thresholds(groups, thresholds, pooled_q)
    return (1 - probs) <= q_row, probs <= q_row


def mondrian_classify_sets(probs, groups, thresholds, pooled_q):
    """mondrian_prediction_sets with classify_sets' labels: 'uncertain'
    (both classes), 'confident' (one), 'empty' (none)."""
    inc_pos, inc_neg = mondrian_prediction_sets(probs, groups, thresholds,
                                                pooled_q)
    both = inc_pos & inc_neg
    empty = ~inc_pos & ~inc_neg
    return np.where(both, "uncertain", np.where(empty, "empty", "confident"))


def coverage_by_group_mondrian(frame, group_col, probs, labels, thresholds,
                               pooled_q, info=None, nominal=0.90):
    """coverage_by_group under Mondrian thresholds: the same reliability
    columns, plus q_used (the threshold the group was scored with),
    threshold_source ('group', 'pooled_fallback', or 'pooled_unseen' for
    a group with no calibration rows at all) and cal_n (from the info
    table returned by mondrian_thresholds; NaN when info is not given)."""
    import pandas as pd
    include_pos, include_neg = mondrian_prediction_sets(
        probs, np.asarray(frame[group_col], dtype=object), thresholds,
        pooled_q)
    labels = np.asarray(labels, dtype=int)
    covered = np.where(labels == 1, include_pos, include_neg)
    set_size = include_pos.astype(int) + include_neg.astype(int)
    work = pd.DataFrame({
        "group": np.asarray(frame[group_col]), "covered": covered,
        "set_size": set_size})
    cal_n, source = {}, {}
    if info is not None:
        for _, r in info.iterrows():
            cal_n[r["group"]] = int(r["cal_n"])
            source[r["group"]] = r["source"]
    rows = []
    for name, g in work.groupby("group"):
        n = len(g)
        cov = float(g["covered"].mean())
        lo, hi = wilson_interval(int(g["covered"].sum()), n)
        if name in thresholds:
            src, cn = "group", cal_n.get(name, float("nan"))
        elif name in source:
            src, cn = source[name], cal_n.get(name, float("nan"))
        else:
            src, cn = "pooled_unseen", 0
        rows.append({
            "group": name, "n": n, "coverage": round(cov, 4),
            "nominal": nominal, "gap": round(cov - nominal, 4),
            "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
            "ci_excludes_nominal": bool(lo > nominal or hi < nominal),
            "mean_set_size": round(float(g["set_size"].mean()), 3),
            "pct_uncertain": round(float((g["set_size"] == 2).mean()), 4),
            "pct_empty": round(float((g["set_size"] == 0).mean()), 4),
            "q_used": thresholds.get(name, pooled_q),
            "threshold_source": src, "cal_n": cn,
        })
    return pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)
