"""Batch recovery decisions using PISDR prediction responses and explicit quotes."""
from dataclasses import dataclass
from math import isfinite


def probability(x):
    if type(x) not in (float, int) or not 0 <= x <= 1 or not isfinite(x):
        raise ValueError("Expected a probability in [0, 1]")
    return x


@dataclass(frozen=True)
class Offer:
    shipment: str
    units: int
    fee: int
    success: float
    days: int
    hours_left: int

    def __post_init__(self):
        if not isinstance(self.shipment, str) or not self.shipment.strip():
            raise ValueError("Shipment ID required")
        if any(type(x) is not int or x <= 0 for x in (self.units, self.fee, self.days)):
            raise ValueError("Units, fee and recoverable days must be positive integers")
        if type(self.hours_left) is not int:
            raise ValueError("Integer hours required")
        probability(self.success)


def loss(units, delay):
    """Default PISDR stockout proxy. Monetary values use whole simulated dollars."""
    return min(units, max(0, 25 * delay - 120)) * delay * 4


def evaluate(offer, risk):
    """Conditional on lateness, delays are uniform over days 1 through 6."""
    joint = probability(risk) * offer.success
    gains = [loss(offer.units, d) - loss(offer.units, max(0, d - offer.days))
             for d in range(1, 7)]
    return dict(net=joint * sum(gains) / 6 - offer.fee,
                days=joint * sum(min(d, offer.days) for d in range(1, 7)) / 6,
                three_plus=joint * 4 / 6 if offer.days >= 3 else 0.0)


def plan(offers, predictions, *, slots, budget, objective="net"):
    """One offer per shipment. predictions maps shipment ID to /predict JSON."""
    if objective not in ("net", "days", "three_plus"):
        raise ValueError("Unknown objective")
    if any(type(x) is not int or x < 0 for x in (slots, budget)):
        raise ValueError("Nonnegative integer constraints required")
    offers = list(offers)
    ids = [o.shipment for o in offers]
    if len(set(ids)) != len(ids) or set(ids) != set(predictions):
        raise ValueError("Need unique shipments and exactly matching prediction IDs")
    states = {(0, 0): (0.0, ())}
    metrics = {}
    for o in sorted(offers, key=lambda item: item.shipment):
        sid = o.shipment
        row = metrics[sid] = evaluate(o, predictions[sid]["late_probability"])
        score = row[objective]
        if o.hours_left <= 0 or score <= 0:
            continue
        for (used, paid), (total, chosen) in list(states.items()):
            key = used + 1, paid + o.fee
            if key[0] > slots or key[1] > budget:
                continue
            if total + score > states.get(key, (0, ()))[0]:
                states[key] = total + score, chosen + (sid,)
    (_, spend), (_, chosen) = max(states.items(), key=lambda item: (item[1][0], -item[0][1]))
    totals = {k: sum(metrics[s][k] for s in chosen) for k in ("net", "days", "three_plus")}
    reasons = {}
    for o in offers:
        sid = o.shipment
        reasons[sid] = ("expired" if o.hours_left <= 0 else
                        "selected" if sid in chosen else
                        "nonpositive score" if metrics[sid][objective] <= 0 else
                        "over budget" if o.fee > budget else "capacity or budget trade-off")
    return dict(selected=chosen, spend=spend, expected_totals=totals,
                days_per_selection=totals["days"]/len(chosen) if chosen else None,
                reasons=reasons)
