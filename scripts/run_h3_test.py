"""H3 test - does the impact simulator's high-impact list agree with the
classifier's high-risk list?

H3 (docs/01): "The impact simulator's top-decile high-impact shipments
overlap the classifier's top-decile risk list by <70%." Recorded as
untested in every report so far. This script tests it on the untouched
temporal test period (n = 45,133) with the same leakage-safe model as
the main experiment.

Rankings compared:
- RISK: the classifier's predicted late probability p on each test
  shipment (computable at booking time).
- IMPACT, two definitions, both the simulator's own quantities:
  * PRIMARY (ex-ante): expected_avertable_cost(units) under the config
    simulator parameters - the expected stockout cost IF the shipment
    is late, the quantity the expected-cost policy multiplies by p.
    Computable at booking time, so this is the comparison a triage
    system could actually act on. Note: on DataCo it is a monotone
    function of Order Item Quantity, which takes only the values 1-5,
    so the impact ranking has just 5 distinct scores.
  * SECONDARY (realized): avertable_cost from shipment_outcomes with
    the config seed - the simulated cost given the REALIZED outcome
    (the oracle's ranking quantity). Ex-post by construction: it
    conditions on lateness the classifier cannot know at booking time,
    so it is reported as a descriptive companion, not the verdict.

Tie handling (the measurement problem this test turns on): both impact
scores are massively tied at the decile boundary (thousands of rows
share the boundary value), so a single top-k list is arbitrary. The
headline statistic is evaluate.top_k_overlap's overlap_expected - the
EXACT expected overlap share under uniform random tie-breaking of both
lists - with a Wilson 95% CI (treating the expected count as a binomial
numerator; the two lists derive from the same sample, so the interval
is approximate and is labeled as such). The stable-order and
threshold-inclusive variants are reported alongside so the tie
sensitivity is visible. Verdict: H3 is supported iff the PRIMARY
definition's expected overlap is < 0.70.
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from pisdr.config import load_config
from pisdr.models import build_dataco_model
from pisdr.data import load_dataco, clean_dataco, TARGET
from pisdr.features import FEATURES_DATACO, add_time_features
from pisdr.splits import temporal_train_cal_test
from pisdr.evaluate import top_k_membership_probs, top_k_overlap
from pisdr.simulator import expected_avertable_cost, shipment_outcomes
from pisdr.uncertainty import wilson_interval

t0 = time.time()
def log(*a): print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)

def main():
    cfg = load_config()
    sim = cfg["simulator"]
    cost_kw = dict(daily_demand=sim["daily_demand"],
                   safety_stock=sim["safety_stock"],
                   delay_days=sim["delay_days"],
                   stockout_cost_per_unit_day=sim["stockout_cost_per_unit_day"])
    df = add_time_features(clean_dataco(load_dataco(cfg["data"]["dataco_path"])))
    train, cal, test = temporal_train_cal_test(df)
    model = build_dataco_model(seed=cfg["experiment"]["seed"],
                               max_iter=cfg["model"]["max_iter"])
    model.fit(train[FEATURES_DATACO], train[TARGET])
    p_test = model.predict_proba(test[FEATURES_DATACO])[:, 1]
    units = test["Order Item Quantity"].to_numpy(dtype=float)
    n = len(test)
    k = int(np.ceil(0.10 * n))
    log(f"test n={n:,} | decile k={k:,}")

    impact_expected = expected_avertable_cost(units, **cost_kw)
    sim_df = pd.DataFrame({"late_delivery_risk": test[TARGET].to_numpy(),
                           "units": units})
    impact_realized = shipment_outcomes(
        sim_df, seed=cfg["experiment"]["seed"], **cost_kw
    )["avertable_cost"].to_numpy()

    risk_membership = top_k_membership_probs(p_test, k)
    total_realized_cost = float(impact_realized.sum())
    risk_capture = float((risk_membership * impact_realized).sum()
                         / total_realized_cost)

    rows = []
    for name, impact in [("expected_avertable_cost (ex-ante, primary)",
                          impact_expected),
                         ("realized_avertable_cost (ex-post, secondary)",
                          impact_realized)]:
        out = top_k_overlap(impact, p_test, frac=0.10)
        exp_count = out["overlap_expected"] * k
        lo, hi = wilson_interval(exp_count, k)
        impact_membership = top_k_membership_probs(impact, k)
        impact_capture = float((impact_membership * impact_realized).sum()
                               / total_realized_cost)
        rho = float(spearmanr(p_test, impact).statistic)
        rows.append({
            "impact_definition": name, "n": n, "k": k,
            "impact_threshold": out["threshold_a"],
            "impact_n_above": out["n_above_a"],
            "impact_n_tied_at_threshold": out["n_tied_a"],
            "risk_threshold": out["threshold_b"],
            "risk_n_above": out["n_above_b"],
            "risk_n_tied_at_threshold": out["n_tied_b"],
            "overlap_expected": round(out["overlap_expected"], 4),
            "overlap_ci_lo": round(lo, 4), "overlap_ci_hi": round(hi, 4),
            "overlap_stable_tiebreak": round(out["overlap_stable"], 4),
            "overlap_inclusive": round(out["overlap_inclusive"], 4),
            "inclusive_size_impact": out["inclusive_size_a"],
            "inclusive_size_risk": out["inclusive_size_b"],
            "spearman_risk_vs_impact": round(rho, 4),
            "realized_cost_share_in_risk_decile": round(risk_capture, 4),
            "realized_cost_share_in_impact_decile": round(impact_capture, 4),
        })
        r = rows[-1]
        log(f"{name}: overlap_expected={r['overlap_expected']:.3f} "
            f"CI=({lo:.3f},{hi:.3f}) stable={r['overlap_stable_tiebreak']:.3f} "
            f"inclusive={r['overlap_inclusive']:.3f} spearman={rho:+.3f} | "
            f"impact ties at boundary: {out['n_tied_a']:,} "
            f"(above: {out['n_above_a']:,})")
        log(f"   realized avertable cost captured: risk decile "
            f"{risk_capture:.1%} vs impact decile {impact_capture:.1%}")
    primary = rows[0]["overlap_expected"]
    verdict = "SUPPORTED" if primary < 0.70 else "NOT SUPPORTED"
    log(f"H3 verdict (primary, ex-ante): overlap {primary:.3f} < 0.70 -> "
        f"H3 {verdict}")
    pd.DataFrame(rows).to_csv("reports/h3_overlap.csv", index=False)
    log("wrote reports/h3_overlap.csv")

if __name__ == "__main__":
    main()
