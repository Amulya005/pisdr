"""Tie-aware top-k ranking overlap tests (the H3 measurement machinery):
with discrete scores the decile boundary can sit inside a tie block of
thousands of rows, and the reported overlap must be the exact
expectation under uniform random tie-breaking, not one arbitrary
ordering."""
import numpy as np
import pytest

from pisdr.evaluate import top_k_membership_probs, top_k_overlap


def test_membership_probs_sum_to_k_and_split_ties_evenly():
    scores = np.array([10.0] * 5 + [1.0] * 5)
    p = top_k_membership_probs(scores, 3)
    assert p.sum() == pytest.approx(3.0)
    np.testing.assert_allclose(p[:5], 3 / 5)  # 5 tied, 3 slots
    assert (p[5:] == 0).all()


def test_no_ties_overlap_is_the_plain_overlap():
    a = np.arange(100.0)          # top 10: values 90..99
    b = np.arange(100.0) + 5      # top 10: same rows (shifted scores)
    out = top_k_overlap(a, b, frac=0.10)
    assert out["k"] == 10
    assert out["overlap_expected"] == 1.0
    assert out["overlap_stable"] == 1.0
    b2 = np.concatenate([np.arange(50.0), np.arange(50.0)])  # disjoint tops
    out2 = top_k_overlap(a, b2, frac=0.10)
    assert out2["overlap_expected"] < 1.0


def test_all_scores_tied_expected_overlap_is_frac():
    # Every row tied in both rankings: each list is a uniform random
    # k-subset, so E[overlap share] = k/n = frac exactly.
    scores = np.ones(1000)
    out = top_k_overlap(scores, scores, frac=0.10)
    assert out["overlap_expected"] == pytest.approx(0.10)
    assert out["n_tied_a"] == 1000 and out["n_above_a"] == 0
    # the inclusive variant degenerates honestly: everyone is "in".
    assert out["inclusive_size_a"] == 1000
    assert out["overlap_inclusive"] == 1.0


def test_boundary_tie_block_hand_computed():
    # a: three 5s then seven 1s; k=2 -> each 5 has membership 2/3.
    # b: the first two rows are its strict top-2.
    a = np.array([5.0, 5.0, 5.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    b = np.array([9.0, 8.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    out = top_k_overlap(a, b, frac=0.2)
    assert out["k"] == 2
    # E|A and B| = 2/3 + 2/3 = 4/3; share = (4/3)/2 = 2/3.
    assert out["overlap_expected"] == pytest.approx(2 / 3)
    # stable sort takes the first two 5s, which are exactly b's top-2.
    assert out["overlap_stable"] == 1.0


def test_overlap_rejects_bad_inputs():
    with pytest.raises(ValueError):
        top_k_overlap([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        top_k_overlap([], [])
    with pytest.raises(ValueError):
        top_k_overlap([1.0, np.nan], [1.0, 2.0])
    with pytest.raises(ValueError):
        top_k_overlap([1.0, 2.0], [1.0, 2.0], frac=1.0)
    with pytest.raises(ValueError):
        top_k_membership_probs([1.0, 2.0], 0)
    with pytest.raises(ValueError):
        top_k_membership_probs([1.0, 2.0], 3)
