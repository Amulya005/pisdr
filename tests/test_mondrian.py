"""Mondrian (group-conditional) conformal tests: per-group thresholds,
the small-group pooled-fallback policy, the +inf rank convention inside
groups, unseen groups, single-class groups, and the coverage table.
Synthetic constructions only - the real-data numbers live in
reports/mondrian_summary.md."""
import numpy as np
import pandas as pd
import pytest

from pisdr.uncertainty import (conformal_threshold, coverage_by_group_mondrian,
                               mondrian_classify_sets, mondrian_prediction_sets,
                               mondrian_thresholds, prediction_sets)


def _rows(rng, n, p_lo, p_hi, flip=0.0):
    """Rows whose model is right with probability 1-flip: p drawn in
    [p_lo, p_hi]; the label agrees with the p>0.5 side except for a
    `flip` share of confident mistakes (score 1 - p(true) near 1)."""
    p = rng.uniform(p_lo, p_hi, n)
    y = (p > 0.5).astype(int)
    bad = rng.random(n) < flip
    y = np.where(bad, 1 - y, y)
    return p, y


# --- equivalence and policy ---

def test_single_group_mondrian_equals_pooled():
    rng = np.random.default_rng(0)
    p, y = _rows(rng, 800, 0.05, 0.95)
    g = np.array(["only"] * 800)
    thresholds, pooled_q, info = mondrian_thresholds(p, y, g, alpha=0.10)
    assert thresholds["only"] == pooled_q == conformal_threshold(p, y, 0.10)
    assert info.iloc[0]["source"] == "group"


def test_tiny_group_falls_back_to_pooled():
    rng = np.random.default_rng(1)
    p_big, y_big = _rows(rng, 1000, 0.05, 0.95)
    p_small, y_small = _rows(rng, 10, 0.05, 0.95)
    p = np.concatenate([p_big, p_small])
    y = np.concatenate([y_big, y_small])
    g = np.array(["big"] * 1000 + ["small"] * 10)
    thresholds, pooled_q, info = mondrian_thresholds(
        p, y, g, alpha=0.10, min_cal_size=50)
    assert "small" not in thresholds
    row = info.set_index("group").loc["small"]
    assert row["source"] == "pooled_fallback"
    assert row["q_used"] == pooled_q
    assert row["cal_n"] == 10


def test_rank_exceeding_group_size_gives_infinite_threshold():
    # min_cal_size=1 forces own-calibration of a 3-row group; at
    # alpha=0.05 the required rank ceil(4*0.95)=4 exceeds n=3, so the
    # threshold is +inf (the module convention), never clipped.
    p = np.array([0.9, 0.8, 0.7, 0.2, 0.3, 0.4, 0.6, 0.55, 0.45, 0.65])
    y = np.array([1, 1, 0, 0, 1, 0, 1, 1, 0, 1])
    g = np.array(["tiny"] * 3 + ["rest"] * 7)
    thresholds, pooled_q, _ = mondrian_thresholds(
        p, y, g, alpha=0.05, min_cal_size=1)
    assert thresholds["tiny"] == float("inf")
    inc_pos, inc_neg = mondrian_prediction_sets(
        np.array([0.5]), np.array(["tiny"]), thresholds, pooled_q)
    assert inc_pos[0] and inc_neg[0]  # +inf: both classes always in


def test_single_class_group_calibrates_without_crashing():
    rng = np.random.default_rng(2)
    p1 = np.full(60, 0.8)
    y1 = np.ones(60, dtype=int)  # group seen with ONE class only
    p2, y2 = _rows(rng, 500, 0.05, 0.95)
    p = np.concatenate([p1, p2])
    y = np.concatenate([y1, y2])
    g = np.array(["oneclass"] * 60 + ["mixed"] * 500)
    thresholds, pooled_q, _ = mondrian_thresholds(
        p, y, g, alpha=0.10, min_cal_size=50)
    # scores are all 1 - 0.8 = 0.2, so the group threshold is exactly 0.2.
    assert thresholds["oneclass"] == pytest.approx(0.2)
    inc_pos, inc_neg = mondrian_prediction_sets(
        np.array([0.8, 0.1]), np.array(["oneclass", "oneclass"]),
        thresholds, pooled_q)
    assert inc_pos[0] and not inc_neg[0]      # 0.2 <= q, 0.8 > q
    assert not inc_pos[1] and inc_neg[1]      # 0.9 > q, 0.1 <= q


def test_unseen_group_uses_pooled_threshold():
    rng = np.random.default_rng(3)
    p, y = _rows(rng, 1000, 0.05, 0.95)
    g = np.array(["known"] * 1000)
    thresholds, pooled_q, _ = mondrian_thresholds(p, y, g, alpha=0.10)
    probe = np.array([0.35, 0.65])
    inc_m = mondrian_prediction_sets(probe, np.array(["ghost", "ghost"]),
                                     thresholds, pooled_q)
    inc_p = prediction_sets(probe, pooled_q)
    assert (inc_m[0] == inc_p[0]).all() and (inc_m[1] == inc_p[1]).all()


def test_mondrian_fixes_the_group_pooled_fails():
    # Group A (majority): honest scores in [0.4, 0.6]. Group B (minority):
    # confident but wrong 30% of the time (scores at 0.95). The pooled
    # threshold is set by A and leaves B near 0.70 coverage; Mondrian
    # gives B its own threshold and restores it.
    rng = np.random.default_rng(42)
    pa, ya = _rows(rng, 6000, 0.4, 0.6)
    pb, yb = _rows(rng, 500, 0.9, 0.99, flip=0.30)
    p_cal = np.concatenate([pa, pb])
    y_cal = np.concatenate([ya, yb])
    g_cal = np.array(["A"] * 6000 + ["B"] * 500)
    thresholds, pooled_q, _ = mondrian_thresholds(p_cal, y_cal, g_cal,
                                                  alpha=0.10)
    pa_t, ya_t = _rows(rng, 3000, 0.4, 0.6)
    pb_t, yb_t = _rows(rng, 3000, 0.9, 0.99, flip=0.30)

    def cov(probs, labels, inc):
        covered = np.where(labels == 1, inc[0], inc[1])
        return covered.mean()

    pooled_b = cov(pb_t, yb_t, prediction_sets(pb_t, pooled_q))
    assert pooled_b < 0.80  # the failure mode the audit found, reproduced
    mond_b = cov(pb_t, yb_t, mondrian_prediction_sets(
        pb_t, np.array(["B"] * 3000), thresholds, pooled_q))
    assert 0.86 <= mond_b <= 1.0
    mond_a = cov(pa_t, ya_t, mondrian_prediction_sets(
        pa_t, np.array(["A"] * 3000), thresholds, pooled_q))
    assert 0.85 <= mond_a <= 0.95


def test_classify_sets_consistent_with_prediction_sets():
    rng = np.random.default_rng(4)
    p, y = _rows(rng, 500, 0.05, 0.95)
    g = np.array(["x"] * 250 + ["y"] * 250)
    thresholds, pooled_q, _ = mondrian_thresholds(p, y, g, alpha=0.10)
    probs = rng.uniform(0, 1, 200)
    groups = np.array(["x", "y", "ghost"] * 66 + ["x", "y"])
    inc_pos, inc_neg = mondrian_prediction_sets(probs, groups, thresholds,
                                                pooled_q)
    labels = mondrian_classify_sets(probs, groups, thresholds, pooled_q)
    both = inc_pos & inc_neg
    empty = ~inc_pos & ~inc_neg
    expect = np.where(both, "uncertain",
                      np.where(empty, "empty", "confident"))
    assert (labels == expect).all()


# --- validation ---

def test_mondrian_rejects_bad_inputs():
    with pytest.raises(ValueError):
        mondrian_thresholds([], [], [])
    with pytest.raises(ValueError):
        mondrian_thresholds([0.5, 0.6], [1, 0], ["a"])  # length mismatch
    with pytest.raises(ValueError):
        mondrian_thresholds([0.5, 0.6], [1, 2], ["a", "a"])  # bad labels
    with pytest.raises(ValueError):
        mondrian_thresholds([0.5, np.nan], [1, 0], ["a", "a"])
    with pytest.raises(ValueError):
        mondrian_thresholds([0.5, 0.6], [1, 0], ["a", "a"], min_cal_size=0)
    with pytest.raises(ValueError):
        mondrian_prediction_sets([0.5], ["a", "b"], {}, 0.5)
    with pytest.raises(ValueError):
        mondrian_prediction_sets([0.5], ["a"], {"a": float("nan")}, 0.5)
    with pytest.raises(ValueError):
        mondrian_prediction_sets([0.5], ["a"], {}, -0.1)


# --- coverage table ---

def test_coverage_table_reports_sources():
    rng = np.random.default_rng(5)
    p_big, y_big = _rows(rng, 1000, 0.05, 0.95)
    p_small, y_small = _rows(rng, 10, 0.05, 0.95)
    p_cal = np.concatenate([p_big, p_small])
    y_cal = np.concatenate([y_big, y_small])
    g_cal = np.array(["big"] * 1000 + ["small"] * 10)
    thresholds, pooled_q, info = mondrian_thresholds(
        p_cal, y_cal, g_cal, alpha=0.10, min_cal_size=50)
    frame = pd.DataFrame({"grp": ["big"] * 50 + ["small"] * 50
                          + ["ghost"] * 50})
    probs = rng.uniform(0.05, 0.95, 150)
    labels = (probs > 0.5).astype(int)
    table = coverage_by_group_mondrian(frame, "grp", probs, labels,
                                       thresholds, pooled_q, info=info)
    t = table.set_index("group")
    assert t.loc["big", "threshold_source"] == "group"
    assert t.loc["small", "threshold_source"] == "pooled_fallback"
    assert t.loc["small", "cal_n"] == 10
    assert t.loc["ghost", "threshold_source"] == "pooled_unseen"
    assert t.loc["ghost", "cal_n"] == 0
    assert t.loc["ghost", "q_used"] == pooled_q
    # coverage column is a real recomputation, not a copy of pooled output:
    inc_pos, inc_neg = mondrian_prediction_sets(
        probs, frame["grp"].to_numpy(), thresholds, pooled_q)
    covered = np.where(labels == 1, inc_pos, inc_neg)
    assert t.loc["big", "coverage"] == round(float(covered[:50].mean()), 4)
