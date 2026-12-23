"""PISDR real-data experiment on DataCo (original v5 CC BY 4.0).

Design (docs/03): three disjoint temporal periods - train / calibration /
test. Features are pre-outcome only (features.EXCLUDED_DATACO documents every
exclusion). The policy comparison runs the simulator on the test period's
REALIZED outcomes: DataCo supplies predictions and realized lateness; the
operational consequences remain simulated under stated assumptions - the two
are never conflated.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from pisdr.config import load_config
from pisdr.models import build_dataco_model
from pisdr.data import load_dataco, clean_dataco, TARGET
from pisdr.features import add_time_features, FEATURES_DATACO
from pisdr.splits import temporal_train_cal_test
from pisdr.evaluate import classification_metrics
from pisdr.uncertainty import conformal_threshold, classify_sets, empirical_coverage
from pisdr.policies import compare_policies


def main():
    cfg = load_config()
    import time
    t0 = time.time()
    def log(*a):
        print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)
    df = clean_dataco(load_dataco(cfg["data"]["dataco_path"]))
    df = add_time_features(df)
    log(f"clean rows: {len(df):,} | period {df['order_date'].min()} to {df['order_date'].max()}")
    train, cal, test = temporal_train_cal_test(
        df, cal_frac=cfg["experiment"]["cal_frac"],
        test_frac=cfg["experiment"]["test_frac"])
    log(f"train {len(train):,} | calibration {len(cal):,} | test {len(test):,}")

    # HistGradientBoosting: a 300-tree random forest is impractical on this
    # dataset size / hardware (a timed-out run is documented in the project
    # log); gradient boosting is the stronger and far faster tabular model.
    model = build_dataco_model(seed=cfg["experiment"]["seed"],
                               max_iter=cfg["model"]["max_iter"])
    model.fit(train[FEATURES_DATACO], train[TARGET])
    p_cal = model.predict_proba(cal[FEATURES_DATACO])[:, 1]
    p_test = model.predict_proba(test[FEATURES_DATACO])[:, 1]

    log("test metrics:", {k: round(v, 3) for k, v in
                             classification_metrics(test[TARGET], p_test).items()})
    q = conformal_threshold(p_cal, cal[TARGET].to_numpy(), alpha=cfg["model"]["conformal_alpha"])
    cov = empirical_coverage(p_test, test[TARGET].to_numpy(), q)
    set_types = classify_sets(p_test, q)
    log(f"conformal q={q:.3f} | empirical coverage on future test: {cov:.3f} "
          f"(nominal 0.90; no guarantee claimed under shift)")

    sim_df = pd.DataFrame({
        "late_delivery_risk": test[TARGET].to_numpy(),
        "units": test["Order Item Quantity"].to_numpy(),
    })
    sim = cfg["simulator"]
    results, set_report = compare_policies(
        sim_df, p_test, set_types,
        test["Days for shipment (scheduled)"].to_numpy(),
        rule_min_days=cfg["policies"]["rule_min_days"],
        threshold=cfg["model"]["threshold"],
        expedite_cost=sim["expedite_cost"],
        daily_demand=sim["daily_demand"], safety_stock=sim["safety_stock"],
        delay_days=sim["delay_days"],
        stockout_cost_per_unit_day=sim["stockout_cost_per_unit_day"],
        expedite_effectiveness=sim["expedite_effectiveness"],
        seed=cfg["experiment"]["seed"])
    log("prediction sets on test:", set_report)
    table = pd.DataFrame(results).T
    print("\nPolicy comparison (simulated consequences of REAL test outcomes):")
    print(table.to_string())
    table.to_csv("reports/dataco_policy_comparison.csv")
    print("\nWrote reports/dataco_policy_comparison.csv")


if __name__ == "__main__":
    main()
