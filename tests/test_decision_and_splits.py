"""Split guards, evaluation metrics, and the decision engine
(expected-cost policy + intervention effectiveness)."""
import numpy as np
import pandas as pd
import pytest

from pisdr.data import make_synthetic_shipments
from pisdr.evaluate import (bootstrap_metric_ci, classification_metrics,
                            threshold_metrics)
from pisdr.policies import compare_policies, expected_cost_mask
from pisdr.simulator import (expected_avertable_cost, simulate_impacts)
from pisdr.splits import (rolling_origin_splits, temporal_split,
                          temporal_train_cal_test)
from pisdr.uncertainty import classify_sets


# --- split guards ---
def test_split_single_timestamp_raises():
    df = pd.DataFrame({"order_date": pd.to_datetime(["2020-01-01"] * 50),
                       "x": range(50)})
    with pytest.raises(ValueError):
        temporal_train_cal_test(df)
    with pytest.raises(ValueError):
        temporal_split(df)


def test_split_tiny_frame_raises():
    df = pd.DataFrame({"order_date": pd.to_datetime(["2020-01-01",
                                                     "2020-01-02"]),
                       "x": [1, 2]})
    with pytest.raises(ValueError):
        temporal_train_cal_test(df)


def test_rolling_splits_reject_impossible_grid():
    df = make_synthetic_shipments(n=100)
    with pytest.raises(ValueError):
        rolling_origin_splits(df, n_splits=10, test_frac=0.5)


# --- evaluation ---
def test_threshold_metrics_known_values():
    y = np.array([1, 1, 0, 0])
    p = np.array([0.9, 0.4, 0.6, 0.1])
    m = threshold_metrics(y, p, threshold=0.5)
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (1, 1, 1, 1)
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["f1"] == 0.5


def test_classification_metrics_single_class_roc_is_nan():
    m = classification_metrics(np.ones(20), np.full(20, 0.7))
    assert np.isnan(m["roc_auc"])
    assert 0.0 <= m["pr_auc"] <= 1.0


def test_classification_metrics_length_mismatch():
    with pytest.raises(ValueError):
        classification_metrics([1, 0], [0.5])


def test_bootstrap_ci_brackets_point_estimate():
    from sklearn.metrics import average_precision_score
    rng = np.random.default_rng(0)
    probs = rng.random(500)
    labels = (rng.random(500) < probs).astype(int)
    point, lo, hi = bootstrap_metric_ci(labels, probs,
                                        average_precision_score,
                                        n_boot=200, seed=1)
    assert lo <= point <= hi


# --- expected-cost decision engine ---
def test_expected_avertable_cost_known_value():
    # demand 25/day, safety 120, delays uniform 1..6, rate $4/unit-day:
    # shortfall(d) = clip(25d - 120, 0, units); only d=5 (5 units) and
    # d=6 (30 units) bind for units >= 30.
    val = expected_avertable_cost(np.array([100.0]), daily_demand=25.0,
                                  safety_stock=120.0, delay_days=6,
                                  stockout_cost_per_unit_day=4.0)
    expected = (0 + 0 + 0 + 0 + 5 * 5 * 4 + 30 * 6 * 4) / 6
    assert abs(val[0] - expected) < 1e-9


def test_expected_avertable_cost_zero_when_safety_covers_all_delays():
    val = expected_avertable_cost(np.array([10.0]), daily_demand=5.0,
                                  safety_stock=1000.0, delay_days=6)
    assert val[0] == 0.0


def test_expected_cost_mask_extremes():
    df = make_synthetic_shipments(n=100)
    assert not expected_cost_mask(df, np.zeros(100)).any()       # p=0: never
    # High demand makes the expected avertable cost dwarf the expedite fee:
    big = expected_cost_mask(df.assign(units=100000), np.ones(100),
                             daily_demand=250.0)
    assert big.all()
    # At the DEFAULT simulator parameters a single small shipment's expected
    # avertable cost (~$137 max) never clears the $180 expedite fee - the
    # same parameter-sensitivity finding the DataCo experiment reported.
    assert not expected_cost_mask(df, np.ones(100)).any()


def test_compare_policies_includes_expected_cost():
    df = make_synthetic_shipments(n=400).reset_index(drop=True)
    rng = np.random.default_rng(1)
    probs = rng.random(len(df))
    results, _ = compare_policies(df, probs, classify_sets(probs, 0.7),
                                  df["scheduled_days"].to_numpy())
    assert "expected_cost" in results
    assert results["expected_cost"]["total_cost"] >= \
        results["oracle"]["total_cost"] - 1e-9


def test_effectiveness_one_reproduces_legacy_simulator():
    df = make_synthetic_shipments(n=300)
    mask = np.zeros(len(df), dtype=bool)
    mask[::3] = True
    legacy = simulate_impacts(df, expedited_mask=mask, seed=7)
    explicit = simulate_impacts(df, expedited_mask=mask, seed=7,
                                expedite_effectiveness=1.0)
    assert legacy.equals(explicit)


def test_imperfect_effectiveness_never_reduces_cost():
    df = make_synthetic_shipments(n=300)
    mask = np.ones(len(df), dtype=bool)
    perfect = simulate_impacts(df, expedited_mask=mask, seed=7,
                               expedite_effectiveness=1.0)
    imperfect = simulate_impacts(df, expedited_mask=mask, seed=7,
                                 expedite_effectiveness=0.5)
    # Same delay draws; a failed intervention can only add cost back.
    assert (imperfect["cost"] >= perfect["cost"]).all()
    assert imperfect["cost"].sum() > perfect["cost"].sum()


def test_effectiveness_validated():
    df = make_synthetic_shipments(n=50)
    with pytest.raises(ValueError):
        simulate_impacts(df, expedite_effectiveness=0.0)
    with pytest.raises(ValueError):
        simulate_impacts(df, expedite_effectiveness=1.5)
