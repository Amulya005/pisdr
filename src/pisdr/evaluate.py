"""Evaluation metrics: predictive (PR-AUC, Brier, calibration error),
uncertainty (interval coverage), reported per split design with the split
design always named alongside the number."""
import numpy as np
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)


def classification_metrics(y_true, probs):
    """Threshold-free metrics. ROC-AUC is undefined when y_true contains a
    single class; it is then reported as NaN (rather than raising an opaque
    sklearn error) so batch evaluation over degenerate folds can proceed
    and the gap is visible in the output."""
    y_true = np.asarray(y_true)
    probs = np.asarray(probs, dtype=float)
    if len(y_true) != len(probs):
        raise ValueError("y_true and probs must have the same length")
    roc = float(roc_auc_score(y_true, probs)) if len(np.unique(y_true)) == 2 \
        else float("nan")
    return {
        "pr_auc": float(average_precision_score(y_true, probs)),
        "roc_auc": roc,
        "brier": float(brier_score_loss(y_true, probs)),
        "calibration_error": expected_calibration_error(y_true, probs),
    }


def threshold_metrics(y_true, probs, threshold=0.5):
    """Threshold-dependent metrics at an explicit decision threshold:
    precision, recall, F1 and the confusion-matrix counts. The threshold
    must always be reported alongside these numbers - they are meaningless
    without it. Zero-division yields 0.0, not an exception."""
    y_true = np.asarray(y_true, dtype=int)
    probs = np.asarray(probs, dtype=float)
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be in [0, 1]")
    pred = (probs >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn),
    }


def bootstrap_metric_ci(y_true, probs, metric_fn, n_boot=1000, seed=42,
                        level=0.95):
    """Percentile bootstrap CI for a scalar metric function of
    (y_true, probs). Resamples cases with replacement using a seeded RNG
    (reproducible). Returns (point_estimate, lo, hi). Resamples where the
    metric is undefined (e.g. a single-class draw for ROC-AUC) are skipped;
    if more than half are undefined the CI is NaN."""
    y_true = np.asarray(y_true)
    probs = np.asarray(probs, dtype=float)
    n = len(y_true)
    if n == 0:
        raise ValueError("cannot bootstrap an empty sample")
    point = float(metric_fn(y_true, probs))
    rng = np.random.default_rng(seed)
    stats = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        try:
            stats.append(float(metric_fn(y_true[idx], probs[idx])))
        except Exception:
            continue
    if len(stats) < n_boot / 2:
        return point, float("nan"), float("nan")
    tail = (1 - level) / 2
    lo, hi = np.quantile(stats, [tail, 1 - tail])
    return point, float(lo), float(hi)


def expected_calibration_error(y_true, probs, bins=10):
    y_true = np.asarray(y_true, dtype=float)
    probs = np.asarray(probs, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    ece = 0.0
    for b in range(bins):
        # First bin is [0, e1] so p == 0.0 is counted; later bins (e_b, e_b+1].
        if b == 0:
            mask = (probs >= edges[b]) & (probs <= edges[b + 1])
        else:
            mask = (probs > edges[b]) & (probs <= edges[b + 1])
        if mask.sum() > 0:
            ece += mask.mean() * abs(y_true[mask].mean() - probs[mask].mean())
    return float(ece)


def top_k_membership_probs(scores, k):
    """Probability that each row belongs to a top-k-by-score list when
    ties at the k-th largest value are broken UNIFORMLY AT RANDOM: 1 for
    rows strictly above the threshold value, m/t for the t rows tied at
    it (m = slots remaining after the strictly-above rows), 0 below.
    Discrete scores (e.g. a simulator cost driven by a 5-value units
    column) can tie thousands of rows at the boundary; a single arbitrary
    tie-break would manufacture whatever overlap it happened to pick, so
    ranking comparisons in this project are stated in terms of these
    membership probabilities instead."""
    scores = np.asarray(scores, dtype=float)
    if scores.size == 0:
        raise ValueError("scores must not be empty")
    if not np.all(np.isfinite(scores)):
        raise ValueError("scores must be finite (no NaN or inf)")
    if not isinstance(k, (int, np.integer)) or not 1 <= k <= len(scores):
        raise ValueError("k must be an int in [1, len(scores)]")
    thr = np.sort(scores)[::-1][k - 1]
    above = scores > thr
    tied = scores == thr
    m = int(k - above.sum())
    probs = np.where(above, 1.0, 0.0)
    if tied.any():
        probs = np.where(tied, m / tied.sum(), probs)
    return probs


def top_k_overlap(scores_a, scores_b, frac=0.10):
    """Tie-aware overlap of two top-frac rankings over the SAME rows
    (H3's design: one ranking by simulator impact, one by classifier
    risk). k = ceil(frac * n); both lists have exactly k slots.

    Returns a dict:
    - overlap_expected: E|A and B| / k under independent uniform random
      tie-breaking of both lists - exactly sum_i pA_i * pB_i / k with
      p from top_k_membership_probs. This is the headline statistic:
      it does not depend on any arbitrary ordering of tied rows.
    - overlap_stable: the overlap of the two lists under one fixed
      deterministic (stable-sort) tie-break - reported so the
      tie-break sensitivity is visible, never used as the verdict.
    - overlap_inclusive / inclusive sizes: lists defined by score >=
      the k-th value (ALL tied rows in), overlap as |A and B| / |A|.
    - per-list threshold value, strictly-above and tied counts.
    """
    a = np.asarray(scores_a, dtype=float)
    b = np.asarray(scores_b, dtype=float)
    if len(a) != len(b):
        raise ValueError("score vectors must have the same length")
    if len(a) == 0:
        raise ValueError("score vectors must not be empty")
    if not 0.0 < frac < 1.0:
        raise ValueError("frac must be in (0, 1)")
    n = len(a)
    k = int(np.ceil(frac * n))
    pa = top_k_membership_probs(a, k)
    pb = top_k_membership_probs(b, k)
    top_a = set(np.argsort(-a, kind="stable")[:k].tolist())
    top_b = set(np.argsort(-b, kind="stable")[:k].tolist())
    thr_a = np.sort(a)[::-1][k - 1]
    thr_b = np.sort(b)[::-1][k - 1]
    inc_a = a >= thr_a
    inc_b = b >= thr_b
    return {
        "n": n, "k": k,
        "overlap_expected": float((pa * pb).sum() / k),
        "overlap_stable": float(len(top_a & top_b) / k),
        "overlap_inclusive": float((inc_a & inc_b).sum() / inc_a.sum()),
        "inclusive_size_a": int(inc_a.sum()),
        "inclusive_size_b": int(inc_b.sum()),
        "threshold_a": float(thr_a), "threshold_b": float(thr_b),
        "n_above_a": int((a > thr_a).sum()),
        "n_tied_a": int((a == thr_a).sum()),
        "n_above_b": int((b > thr_b).sum()),
        "n_tied_b": int((b == thr_b).sum()),
    }
