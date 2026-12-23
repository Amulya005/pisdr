"""Paired retrospective ranking audit, using the original daily review budget."""
import numpy as np
import pandas as pd

from .delay_audit import KEY, PLAN, compare


def selected_sets(train, test):
    if train.order_date.max() >= test.order_date.min():
        raise ValueError("Training must precede evaluation")
    if set(train[KEY]) & set(test[KEY]):
        raise ValueError("Overlapping orders")
    t = test.copy()
    t["schedule"] = t[PLAN].map(train.groupby(PLAN).excess.mean()).fillna(train.excess.mean())
    late = train[train.excess > 0]
    severity = late.groupby(PLAN).excess.mean()
    t["weighted"] = t.risk*t[PLAN].map(severity).fillna(late.excess.mean() if len(late) else 0)
    # Direct schedule-only comparator for the binary three-day objective.
    history = train.assign(hit=train.excess.ge(3))
    t["schedule3"] = t[PLAN].map(history.groupby(PLAN).hit.mean()).fillna(history.hit.mean())
    t["hit"] = t.excess.ge(3).astype(int)
    t["capped"] = t.excess.clip(upper=3)
    t["slots"] = (t.groupby("day")[KEY].transform("size")+9)//10
    out = {}
    for method in ("schedule","schedule3","risk","weighted","excess"):
        ranked = t.sort_values(["day",method,"order_date",KEY],ascending=[True,False,True,True])
        out[method] = ranked[ranked.groupby("day").cumcount() < ranked.slots].copy()
    return out


def paired(a, b, draws=5000, seed=847101):
    # Sample whole calendar weeks in matched pairs. Ratio of totals, not mean of weekly rates.
    def totals(x):
        return x.groupby("day").agg(n=(KEY,"size"),days=("excess","sum"),hits=("hit","sum"))
    left, right = totals(a), totals(b)
    if not left.n.equals(right.n):
        raise ValueError("Unequal daily capacity")
    diff = left.copy()
    diff[["days","hits"]] -= right[["days","hits"]]
    weekly = diff.groupby(diff.index.to_period("W-SUN")).sum().to_numpy(dtype=float)
    point = weekly[:,1:].sum(axis=0)/weekly[:,0].sum()
    if len(weekly) < 8:
        return point, None, len(weekly)
    rng = np.random.default_rng(seed)
    samples = weekly[rng.integers(len(weekly),size=(draws,len(weekly)))].sum(axis=1)
    return point, np.quantile(samples[:,1:]/samples[:,0,None],[.025,.975],axis=0), len(weekly)


def report(train, test):
    sets = selected_sets(train,test)
    previous = compare(train,test)
    for key in ("risk","schedule","weighted","oracle"):
        x = sets["excess" if key=="oracle" else key]
        if (len(x),x.excess.sum(),x.hit.sum()) != tuple(previous[key][k] for k in ("selected","days","three_plus")):
            raise ValueError("Previous audit mismatch: "+key)
    print("Historical daily review. Same test period reused. Exploratory only.")
    print("All orders",len(test),"3+ cases",int(test.excess.ge(3).sum()))
    print("method     slots  excess_days 3+hits precision recall capped_mean")
    total = test.excess.ge(3).sum()
    for key,x in sets.items():
        recall = f"{x.hit.sum()/total:.2%}" if total else "NA"
        print(f"{'hindsight' if key=='excess' else key:10} {len(x):5} {x.excess.sum():11.0f} {x.hit.sum():6} {x.hit.mean():9.2%} {recall:>7} {x.capped.mean():.4f}")
    print("capped_mean = ceiling if at most 3 excess days could be removed per order.")
    for key in ("schedule","schedule3","risk"):
        a,b = sets["weighted"],sets[key]
        point,ci,n = paired(a,b)
        print(f"weighted minus {key}: {n} calendar weeks, {len(set(a[KEY])-set(b[KEY]))} swapped slots")
        for j,(label,scale) in enumerate([("days/slot",1),("3+ precision in pp",100)]):
            bounds = "insufficient weeks" if ci is None else f"[{scale*ci[0,j]:+.4f}, {scale*ci[1,j]:+.4f}]"
            print(f"  {label}: {point[j]*scale:+.4f}  weekly bootstrap 95% {bounds}")
    print("Pointwise paired intervals assume independent weeks. No claim of treatment benefit.")
