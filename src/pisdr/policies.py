"""Recovery-action policies compared in the simulator (RQ2, RQ4, RQ5).

- rule_based: expedite any shipment with scheduled transit >= a fixed number
  of days (a simple, understandable operations rule; ignores the model).
- point_prediction: expedite when the model's predicted probability clears a
  fixed threshold.
- uncertainty_aware: expedite when the predicted probability clears the
  threshold OR the conformal layer flags the case as uncertain (both classes
  in the prediction set). Empty prediction sets are reported, not acted on
  silently - see compare_policies output.
- cost_minimizing_oracle: knows the simulated outcomes and, per shipment,
  expedites exactly when the expedite cost is LOWER than the stockout cost
  it averts. Under the simulator's independence assumption this is the true
  minimum-cost action set, so decision regret against it is well defined.
- expected_cost: the oracle's rule applied to PREDICTIONS instead of known
  outcomes (the decision-layer redesign the sensitivity report defined as
  the next iteration): expedite iff
      p_late * expedite_effectiveness * E[avertable cost | late]
          > expedite_cost,
  with the expectation taken exactly over the simulator's delay
  distribution (simulator.expected_avertable_cost). No threshold on the
  probability itself and no use of prediction-set membership.
"""
import numpy as np
from .simulator import (expected_avertable_cost, simulate_impacts,
                        shipment_outcomes)

_SIM_COST_KEYS = ("daily_demand", "safety_stock", "delay_days",
                  "stockout_cost_per_unit_day")


def expected_cost_mask(df, probs, expedite_cost=180.0,
                       expedite_effectiveness=1.0, **sim_kw):
    """Expected-cost decision rule: expedite exactly the shipments whose
    predicted expected avertable cost exceeds the cost of expediting."""
    cost_kw = {k: sim_kw[k] for k in _SIM_COST_KEYS if k in sim_kw}
    exp_cost = (np.asarray(probs, dtype=float) * expedite_effectiveness
                * expected_avertable_cost(df["units"].to_numpy(), **cost_kw))
    return exp_cost > expedite_cost


def _evaluate(df, mask, expedite_cost=180.0, **sim_kw):
    out = simulate_impacts(df, expedite_cost=expedite_cost,
                           expedited_mask=mask, **sim_kw)
    return {
        "total_cost": float(out["cost"].sum()),
        "stockouts": int(out["stockout"].sum()),
        "expedited": int(np.asarray(mask).sum()),
        "service_level": float(1 - out["stockout"].mean()),
    }


def cost_minimizing_oracle_mask(df, expedite_cost=180.0,
                                expedite_effectiveness=1.0, **sim_kw):
    """Expedite exactly the shipments whose avertable stockout cost exceeds
    the cost of expediting them. Under imperfect effectiveness the
    expected-cost form of the rule applies: expedite iff
    effectiveness * avertable_cost > expedite_cost (an expedited shipment
    pays the expedite cost plus, with probability 1 - effectiveness, the
    stockout cost anyway). At effectiveness = 1.0 this is the original
    rule, unchanged."""
    out = shipment_outcomes(df, **sim_kw)
    return (expedite_effectiveness * out["avertable_cost"].to_numpy()
            > expedite_cost)


def compare_policies(df, probs, set_types, scheduled_days,
                     rule_min_days=7, threshold=0.5, expedite_cost=180.0,
                     **sim_kw):
    uncertain_mask = np.asarray(set_types) == "uncertain"
    results = {}
    results["rule_based"] = _evaluate(df, scheduled_days >= rule_min_days,
                                      expedite_cost, **sim_kw)
    results["point_prediction"] = _evaluate(df, probs >= threshold,
                                            expedite_cost, **sim_kw)
    results["uncertainty_aware"] = _evaluate(
        df, (probs >= threshold) | uncertain_mask, expedite_cost, **sim_kw)
    eff = sim_kw.get("expedite_effectiveness", 1.0)
    outcome_kw = {k: v for k, v in sim_kw.items()
                  if k != "expedite_effectiveness"}
    results["expected_cost"] = _evaluate(
        df, expected_cost_mask(df, probs, expedite_cost, eff, **outcome_kw),
        expedite_cost, **sim_kw)
    results["oracle"] = _evaluate(
        df, cost_minimizing_oracle_mask(df, expedite_cost, eff,
                                        **outcome_kw),
        expedite_cost, **sim_kw)
    results["no_action"] = _evaluate(df, np.zeros(len(df), dtype=bool),
                                     expedite_cost, **sim_kw)
    oracle_cost = results["oracle"]["total_cost"]
    for res in results.values():
        res["decision_regret"] = float(res["total_cost"] - oracle_cost)
    return results, {"empty_sets": int((np.asarray(set_types) == "empty").sum()),
                     "uncertain_sets": int(uncertain_mask.sum())}
