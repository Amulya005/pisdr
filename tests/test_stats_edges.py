"""Edge-case tests for conformal prediction and PSI: invalid inputs must
fail loudly with ValueError, never silently produce numbers."""
import numpy as np
import pytest

from pisdr.drift import population_stability_index
from pisdr.uncertainty import (conformal_threshold, empirical_coverage,
                               prediction_sets)


# --- conformal input validation ---
def test_conformal_rejects_alpha_out_of_range():
    with pytest.raises(ValueError):
        conformal_threshold([0.5, 0.6], [1, 0], alpha=1.0)
    with pytest.raises(ValueError):
        conformal_threshold([0.5, 0.6], [1, 0], alpha=0.0)


def test_conformal_rejects_nan_and_out_of_range_probs():
    with pytest.raises(ValueError):
        conformal_threshold([0.5, np.nan], [1, 0])
    with pytest.raises(ValueError):
        conformal_threshold([0.5, 1.4], [1, 0])


def test_conformal_rejects_empty_calibration():
    with pytest.raises(ValueError):
        conformal_threshold([], [])


def test_conformal_rejects_length_mismatch_and_bad_labels():
    with pytest.raises(ValueError):
        conformal_threshold([0.5, 0.6, 0.7], [1, 0])
    with pytest.raises(ValueError):
        conformal_threshold([0.5, 0.6], [1, 2])


def test_conformal_boundary_probs_zero_and_one():
    q = conformal_threshold([0.0, 1.0, 0.0, 1.0], [0, 1, 0, 1], alpha=0.5)
    assert 0.0 <= q <= 1.0


def test_prediction_sets_reject_nan_q_and_bad_probs():
    with pytest.raises(ValueError):
        prediction_sets([0.5], float("nan"))
    with pytest.raises(ValueError):
        prediction_sets([1.2], 0.5)
    # +inf q is the legitimate small-calibration convention:
    inc_pos, inc_neg = prediction_sets([0.5], float("inf"))
    assert inc_pos[0] and inc_neg[0]


def test_coverage_rejects_empty():
    with pytest.raises(ValueError):
        empirical_coverage([], [], 0.5)


# --- PSI edge cases ---
def test_psi_constant_same_value_is_zero():
    assert population_stability_index([3.0] * 100, [3.0] * 50) == 0.0


def test_psi_constant_moved_is_infinite():
    assert population_stability_index([3.0] * 100, [4.0] * 50) == float("inf")


def test_psi_drops_nan():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, 2000)
    x_nan = x.copy()
    x_nan[::10] = np.nan
    assert population_stability_index(x_nan, x) < 0.01


def test_psi_empty_raises():
    with pytest.raises(ValueError):
        population_stability_index([], [1.0, 2.0])
    with pytest.raises(ValueError):
        population_stability_index([np.nan, np.nan], [1.0, 2.0])


def test_psi_low_cardinality_feature():
    e = np.array([1, 2, 3, 4] * 250, dtype=float)
    a = np.array([1, 2, 3, 4] * 250, dtype=float)
    assert population_stability_index(e, a) < 0.01
    shifted = np.array([4] * 1000, dtype=float)
    assert population_stability_index(e, shifted) > 0.25
