"""Mondrian (group-conditional) conformal audit - the remedy phase the
Improvement A audit defined but did not implement.

Question: does calibrating a SEPARATE conformal threshold per group -
on that group's calibration-period scores only - repair the subgroup
failures the pooled threshold produced (Second Class shipping at 0.768
coverage vs 0.90 nominal; the p<0.3 risk band at 0.594), and what does
the repair cost in prediction-set size?

Design (identical pipeline to run_coverage_audit.py, so pooled numbers
here must reproduce that audit exactly):
- Same temporal train / calibration / test split, same model, same
  pooled threshold (q = 0.644) calibrated on the calibration period only.
- Two grouping dimensions, each Mondrian-calibrated independently:
  Shipping Mode (the audit's headline failure) and predicted-risk band
  (bands are a function of the model's own score, so group membership
  is known at prediction time for calibration and test rows alike).
- Small-group policy from pisdr.uncertainty.mondrian_thresholds: groups
  with fewer than model.mondrian_min_cal_size calibration rows use the
  pooled threshold and are flagged as such. No group in either
  dimension comes close to that floor here (smallest: p<0.3 band, 424).
- Evaluation is on the same untouched test period. Mondrian's coverage
  statement is per-group and rests on within-group exchangeability;
  under temporal shift that can still fail, so what is reported is
  EMPIRICAL per-group coverage, exactly as in the pooled audit.
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import pandas as pd

from pisdr.config import load_config
from pisdr.models import build_dataco_model
from pisdr.data import load_dataco, clean_dataco, TARGET
from pisdr.features import FEATURES_DATACO, add_time_features
from pisdr.splits import temporal_train_cal_test
from pisdr.uncertainty import (conformal_threshold, coverage_by_group,
                               coverage_by_group_mondrian,
                               empirical_coverage, mondrian_prediction_sets,
                               mondrian_thresholds)

t0 = time.time()
def log(*a): print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)

BAND_EDGES = [0, 0.3, 0.5, 0.7, 1.0]
BAND_LABELS = ["p<0.3", "0.3-0.5", "0.5-0.7", "p>=0.7"]

def bands(probs):
    return pd.cut(probs, BAND_EDGES, labels=BAND_LABELS,
                  include_lowest=True).astype(str)

def overall_row(dimension, method, probs, labels, inc_pos, inc_neg):
    from pisdr.uncertainty import wilson_interval
    covered = np.where(labels == 1, inc_pos, inc_neg)
    set_size = inc_pos.astype(int) + inc_neg.astype(int)
    cov = float(covered.mean())
    lo, hi = wilson_interval(int(covered.sum()), len(labels))
    return {"dimension": dimension, "method": method, "group": "ALL",
            "n": len(labels), "coverage": round(cov, 4), "nominal": 0.90,
            "gap": round(cov - 0.90, 4), "ci_lo": round(lo, 4),
            "ci_hi": round(hi, 4),
            "ci_excludes_nominal": bool(lo > 0.90 or hi < 0.90),
            "mean_set_size": round(float(set_size.mean()), 3),
            "pct_uncertain": round(float((set_size == 2).mean()), 4),
            "pct_empty": round(float((set_size == 0).mean()), 4),
            "q_used": np.nan, "threshold_source": "", "cal_n": np.nan}

def main():
    cfg = load_config()
    alpha = cfg["model"]["conformal_alpha"]
    min_cal = cfg["model"]["mondrian_min_cal_size"]
    nominal = 1 - alpha
    df = add_time_features(clean_dataco(load_dataco(cfg["data"]["dataco_path"])))
    train, cal, test = temporal_train_cal_test(df)
    model = build_dataco_model(seed=cfg["experiment"]["seed"],
                               max_iter=cfg["model"]["max_iter"])
    model.fit(train[FEATURES_DATACO], train[TARGET])
    p_cal = model.predict_proba(cal[FEATURES_DATACO])[:, 1]
    p_test = model.predict_proba(test[FEATURES_DATACO])[:, 1]
    y_cal = cal[TARGET].to_numpy()
    y = test[TARGET].to_numpy()
    q_pool = conformal_threshold(p_cal, y_cal, alpha=alpha)
    log(f"pooled q={q_pool:.4f} | overall pooled test coverage "
        f"{empirical_coverage(p_test, y, q_pool):.3f} (nominal {nominal}) "
        f"| n={len(test):,}")

    cal = cal.copy(); test = test.copy()
    cal["risk_band"] = bands(p_cal)
    test["risk_band"] = bands(p_test)

    from pisdr.uncertainty import prediction_sets
    inc_pool = prediction_sets(p_test, q_pool)
    tables = []
    for dim, cal_groups, test_groups in [
            ("Shipping Mode", cal["Shipping Mode"].to_numpy(),
             test["Shipping Mode"].to_numpy()),
            ("risk_band", cal["risk_band"].to_numpy(),
             test["risk_band"].to_numpy())]:
        thresholds, pooled_q, info = mondrian_thresholds(
            p_cal, y_cal, cal_groups, alpha=alpha, min_cal_size=min_cal)
        assert pooled_q == q_pool
        log(f"{dim}: thresholds " + ", ".join(
            f"{g}={thresholds.get(g, pooled_q):.3f}"
            f"({'group' if g in thresholds else 'POOLED-FALLBACK'})"
            for g in info["group"]))
        pooled_t = coverage_by_group(test, dim, p_test, y, q_pool,
                                     nominal=nominal)
        pooled_t.insert(1, "method", "pooled")
        pooled_t["q_used"] = q_pool
        pooled_t["threshold_source"] = "pooled"
        pooled_t["cal_n"] = pooled_t["group"].map(
            info.set_index("group")["cal_n"])
        mond_t = coverage_by_group_mondrian(test, dim, p_test, y,
                                            thresholds, pooled_q,
                                            info=info, nominal=nominal)
        mond_t.insert(1, "method", "mondrian")
        for t in (pooled_t, mond_t):
            t.insert(0, "dimension", dim)
            tables.append(t)
        inc_m = mondrian_prediction_sets(p_test, test_groups, thresholds,
                                         pooled_q)
        tables.append(pd.DataFrame([overall_row(dim, "pooled", p_test, y,
                                                *inc_pool)]))
        tables.append(pd.DataFrame([overall_row(dim, "mondrian", p_test, y,
                                                *inc_m)]))
        for _, r in mond_t.iterrows():
            p_row = pooled_t[pooled_t["group"] == r["group"]].iloc[0]
            log(f"   {r['group']}: pooled {p_row['coverage']:.3f} "
                f"(set {p_row['mean_set_size']:.2f}) -> mondrian "
                f"{r['coverage']:.3f} (set {r['mean_set_size']:.2f}, "
                f"q={r['q_used']:.3f} via {r['threshold_source']}, "
                f"cal n={int(r['cal_n']) if r['cal_n'] == r['cal_n'] else '?'})")
        cov_m = float(np.where(y == 1, inc_m[0], inc_m[1]).mean())
        size_m = float((inc_m[0].astype(int) + inc_m[1].astype(int)).mean())
        size_p = float((inc_pool[0].astype(int)
                        + inc_pool[1].astype(int)).mean())
        log(f"   OVERALL under {dim} Mondrian: coverage {cov_m:.3f}, "
            f"mean set size {size_m:.3f} (pooled {size_p:.3f})")
    out = pd.concat(tables, ignore_index=True)
    out.to_csv("reports/mondrian_audit.csv", index=False)
    log("wrote reports/mondrian_audit.csv")

if __name__ == "__main__":
    main()
