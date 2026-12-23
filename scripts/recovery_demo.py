"""Run from the repository root with python scripts/recovery_demo.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pisdr.recovery import Offer, plan

if __name__ == "__main__":
    offers = [Offer("A", 50, 40, .90, 2, 4), Offer("B", 10, 35, .85, 5, 2),
              Offer("C", 45, 35, .80, 3, 1), Offer("D", 40, 10, .95, 5, 0)]
    predictions = {k: {"late_probability": p} for k, p in
                   zip("ABCD", (.90, .92, .75, .95))}
    print("Synthetic quotes and probabilities. Model training is not required.")
    for goal in ("net", "days", "three_plus"):
        r = plan(offers, predictions, slots=2, budget=70, objective=goal)
        t = r["expected_totals"]
        print(f"{goal}: {r['selected']} spend={r['spend']} expected net={t['net']:.2f}"
              f" days/selection={r['days_per_selection']:.3f} expected 3+ count={t['three_plus']:.3f}")
        print(r["reasons"])
