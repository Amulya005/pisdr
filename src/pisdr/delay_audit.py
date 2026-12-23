"""Retrospective opportunity screen. Never use future shipping days to rank live orders."""
import numpy as np
import pandas as pd

KEY = "Order Id"
PLAN = "Days for shipment (scheduled)"
ACTUAL = "Days for shipping (real)"


def orders(frame, probabilities):
    """Collapse lines to orders only when booking and duration fields agree."""
    x = frame[[KEY, "order_date", PLAN, ACTUAL, "Delivery Status"]].copy()
    x["risk"] = np.asarray(probabilities, dtype=float)
    if x.empty or x.isna().any().any() or not x.risk.between(0,1).all():
        raise ValueError("Empty input, missing audit fields or invalid probability")
    if not np.isfinite(x[[PLAN, ACTUAL]].to_numpy()).all() or (x[[PLAN, ACTUAL]] < 0).any().any():
        raise ValueError("Invalid durations")
    groups = x.groupby(KEY, sort=False)
    if (groups[["order_date", PLAN, ACTUAL, "Delivery Status"]].nunique() > 1).any().any():
        raise ValueError("Inconsistent order lines. Inspect shipment units before ranking.")
    y = groups.first()
    y["risk"] = groups.risk.mean()
    y["cancelled"] = y["Delivery Status"].str.lower().str.contains("cancel",regex=False)
    y["excess"] = (y[ACTUAL]-y[PLAN]).clip(lower=0).where(~y.cancelled,0)
    y["day"] = y.order_date.dt.normalize()
    return y.reset_index()


def compare(train, test):
    """Daily 10% review budget, rounded up. All methods get identical slots."""
    if set(train[KEY]) & set(test[KEY]):
        raise ValueError("Order spans training and test")
    t = test.copy()
    # Two simple competitors fitted strictly on earlier orders.
    t["schedule"] = t[PLAN].map(train.groupby(PLAN).excess.mean()).fillna(train.excess.mean())
    late = train[train.excess > 0]
    t["weighted"] = t.risk*t[PLAN].map(late.groupby(PLAN).excess.mean()).fillna(
        late.excess.mean() if len(late) else 0)
    t["fifo"] = 0
    t["oracle"] = t.excess
    t["slots"] = (t.groupby("day")[KEY].transform("size")+9)//10
    result = {}
    for method in ("fifo","schedule","risk","weighted","oracle"):
        ranked = t.sort_values(["day",method,"order_date",KEY],ascending=[True,False,True,True])
        selected = ranked[ranked.groupby("day").cumcount() < ranked.slots]
        result[method] = dict(selected=len(selected),cancelled=int(selected.cancelled.sum()),
                              days=int(selected.excess.sum()),mean=round(float(selected.excess.mean()),4),
                              three_plus=int((selected.excess>=3).sum()))
    return result
