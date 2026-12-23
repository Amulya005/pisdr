"""Check both the daily reducer and archived fold-to-total reconciliation."""
import csv
import math
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_configuration_and_non_additive_measures(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from phase13 import ADDITIVE, aggregate_daily

    default = dict.fromkeys(ADDITIVE, 0)
    default.update(fold="A", policy="example", truth="1.0", hours=6, orders=10)
    first = dict(default, day=1, selected=1, threshold_sum=.5, fees=2, gross=5, days=1, savings=-2)
    second = dict(default, day=2, selected=3, threshold_sum=3, fees=6, gross=15, days=7, savings=10)
    frame = pd.DataFrame([first, second, dict(default, day=1, hours=1)])
    summary = aggregate_daily(frame, by_fold=True).reset_index()
    assert set(summary.hours) == {1, 6}
    row = summary[summary.hours == 6].iloc[0]
    assert row.forecast_threshold == .875
    assert row.break_even == .6
    assert row.days_per_attempt == 2
    assert row.abstention == .8
    assert row.worst_day == -2
    assert row.unused_slots == 8
    assert summary.loc[summary.hours == 1, ["days_per_attempt", "forecast_threshold", "break_even"]].isna().all().all()
    with pytest.raises(ValueError, match="Duplicate"):
        aggregate_daily(pd.DataFrame([first, first]))


def test_all_six_hour_records_reconcile():
    def records(filename):
        with (ROOT / "reports" / filename).open(encoding="utf-8-sig") as stream:
            return list(csv.DictReader(stream))

    def key(row):
        return row["policy"], row["truth"]

    folds = records("phase13_folds.csv")
    full = [r for r in records("robust_policy_comparison.csv") if r["hours"] == "6"]
    assert len(full) == len(set(map(key, full))) == 130
    assert len(folds) == 390 and {x["hours"] for x in folds} == {"6"}
    for total in full:
        parts = [x for x in folds if key(x) == key(total)]
        assert len(parts) == 3
        assert {x["fold"] for x in parts} == {"2016-06-04", "2016-09-02", "2016-12-01"}
        assert all(set(x) == set(total) | {"fold"} for x in parts)
        for k in ("orders", "selected", "premium", "fees", "expired", "hits", "common_draw", "unused_slots"):
            assert sum(int(x[k]) for x in parts) == int(total[k]), (key(total), k)
        for k in ("predicted", "gross", "seconds", "savings", "regret", "failures",
                  "wasted_fees", "days", "resolved"):
            # Independently serialized sums can differ by a few ULPs.
            target = float(total[k])
            assert math.fsum(float(x[k]) for x in parts) == pytest.approx(
                target, rel=0, abs=max(1e-12, 4*math.ulp(target))), (key(total), k)
        assert min(float(x["worst_day"]) for x in parts) == float(total["worst_day"])
        for row in [*parts, total]:
            n = int(row["selected"])
            assert int(row["unused_slots"]) == (1620 if row is total else 540) - n
            assert float(row["abstention"]) == pytest.approx(1-n/int(row["orders"]), abs=1e-12, rel=0)
            for field, num, den in (("break_even", n+int(row["fees"]), float(row["gross"])),
                                    ("days_per_attempt", float(row["days"]), n)):
                if den:
                    assert float(row[field]) == pytest.approx(num/den, abs=1e-12, rel=0)
                else:
                    assert row[field] == ""
            assert bool(row["forecast_threshold"]) == bool(n)
        if int(total["selected"]):
            weighted = math.fsum(float(x["forecast_threshold"] or 0)*int(x["selected"]) for x in parts)
            assert weighted/int(total["selected"]) == pytest.approx(float(total["forecast_threshold"]),
                                                                      abs=1e-12, rel=0)
