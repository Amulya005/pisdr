"""Replay matched synthetic lab draws without reading any future outcomes in plan()."""
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pisdr.recovery import Offer, loss, plan


def replay(start, slots, budget, tick):
    totals = {k: [0,0,0,0] for k in ("net", "days", "three_plus")}
    for seed in range(start,start+500):
        rng = random.Random(seed)
        offers, predictions = [], {}
        for i in range(40):
            sid = str(i).zfill(2)
            predictions[sid] = {"late_probability": rng.uniform(.05,.95)}
            offers.append(Offer(sid,rng.randint(3,55),tick*rng.randint(1,5),
                                rng.uniform(.15,.95),rng.randint(1,5),rng.randint(-4,20)))
        decisions = {k:plan(offers,predictions,slots=slots,budget=budget,objective=k)
                     for k in totals}
        for offer in offers:
            sid = offer.shipment
            u, d, v = rng.random(),rng.randint(1,6),rng.random()
            delay = d if u < predictions[sid]["late_probability"] else 0
            saved = min(delay,offer.days) if v < offer.success else 0
            for k, result in decisions.items():
                if sid in result["selected"]:
                    totals[k][0] += 1
                    totals[k][1] += saved
                    totals[k][2] += int(saved >= 3)
                    totals[k][3] += loss(offer.units,delay) - loss(offer.units,delay-saved) - offer.fee
    for k,(n,days,hits,net) in totals.items():
        print(f"{start} {k:10} {n:5} {days:5} {days/n:.3f} {hits:5} {net/500:8.2f}")


if __name__ == "__main__":
    print("Synthetic matched replay. Positive savings favor intervention.")
    print("seed   goal       count  days  mean   3+   savings/batch")
    replay(847101,5,600,50)
    replay(951771,3,90,15)
