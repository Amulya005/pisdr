"""Local aggregate reproduction and rolling evaluation."""
import sys
from pathlib import Path
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd
from sklearn.ensemble import (RandomForestClassifier, HistGradientBoostingClassifier,
                              HistGradientBoostingRegressor)
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.isotonic import IsotonicRegression
from pisdr.artifact import load_artifact
from pisdr.data import clean_dataco, load_dataco, TARGET
from pisdr.config import load_config
from pisdr.delay_audit import orders, KEY, ACTUAL, PLAN
from pisdr.features import add_time_features, FEATURES_DATACO
from pisdr.splits import temporal_train_cal_test
from pisdr.evaluate import classification_metrics, threshold_metrics

OUT = Path("reports")


def reproduce():
    cfg = load_config()
    raw = load_dataco(cfg["data"]["dataco_path"])
    f = add_time_features(clean_dataco(raw))
    a, b, c = temporal_train_cal_test(f)
    assert not (set(a[KEY]) & set(b[KEY]) or set(pd.concat([a,b])[KEY]) & set(c[KEY]))
    model, _ = load_artifact(cfg["training"]["artifact_dir"], expected_schema_version=1)
    p = model["model"].predict_proba(c[FEATURES_DATACO])[:,1]
    print("loaded cleaned splits", len(raw), len(f), len(a), len(b), len(c))
    print(classification_metrics(c[TARGET], p), threshold_metrics(c[TARGET], p))
    ship = pd.to_datetime(f["shipping date (DateOrders)"])
    for part, future in [(a,b),(b,c)]:
        print("boundary and shipping at/after", future.order_date.min(),
              part.loc[ship.loc[part.index] >= future.order_date.min(),KEY].nunique())
    print("duration mismatch", ((ship-f.order_date).dt.total_seconds()/86400 != f[ACTUAL]).sum())
    x = orders(f, np.zeros(len(f))).set_index(KEY)
    g = f.groupby(KEY)
    print("orders multi cancellations max duration label disagreements",
          len(x), (g.size()>1).sum(), x.cancelled.sum(), x[ACTUAL].max(),
          (f[TARGET] != f[KEY].map(x.excess.gt(0))).sum())
    print(pd.crosstab(x[PLAN], x.excess))
    # Independent daily screen without compare() or selected_sets().
    train = x.loc[a[KEY].unique()]
    test = x.loc[c[KEY].unique()].copy()
    test["risk"] = pd.Series(p,index=c[KEY]).groupby(level=0).mean()
    test["weighted"] = test.risk * test[PLAN].map(train[train.excess>0].groupby(PLAN).excess.mean())
    for key in ("risk","weighted","excess"):
        ranked = test.sort_values([key,"order_date",KEY], ascending=[False,True,True])
        daily = ranked.groupby("day")
        picked = ranked[daily.cumcount() < np.ceil(daily.excess.transform("size")/10)]
        print(key,len(picked),picked.excess.mean(),picked.excess.ge(3).sum())
    x["units"] = g["Order Item Quantity"].sum()
    x["total"] = g["Order Item Total"].sum()
    x["dow"] = x.day.dt.day_of_week
    x["month"] = x.day.dt.month
    for col in ("Type","Market","Customer Segment","Shipping Mode"):
        assert g[col].nunique().max() == 1
        x[col] = g[col].first()
    return x[x.day < c.order_date.min().normalize()].reset_index().sort_values(["order_date",KEY])


def partitions(x, origin):
    delta = pd.Timedelta
    return (x[x.day < origin-delta(days=74)],
            x[x.day.between(origin-delta(days=67),origin-delta(days=8))],
            x[x.day.between(origin,origin+delta(days=89))])


def benchmark(x):
    rows, predictions = [], []
    for offset in (269,179,89):
        origin = x.day.max()-pd.Timedelta(days=offset)
        train, cal, test = partitions(x, origin)
        print(origin, len(train), len(cal), len(test), flush=True)
        t = test[[KEY,"day","order_date",PLAN,"excess","cancelled"]].copy()
        t["fold"] = origin.date()
        prep = ColumnTransformer([
            ("numeric",StandardScaler(),["units","total"]),
            ("cat",OneHotEncoder(handle_unknown="ignore",sparse_output=False),
             [PLAN,"dow","month","Type","Market","Customer Segment","Shipping Mode"])])
        A = prep.fit_transform(train)
        B, C = prep.transform(cal), prep.transform(test)
        late = train.excess.gt(0)
        positive = train[late]
        t["schedule"] = t[PLAN].map(train.groupby(PLAN).excess.mean())
        t["prior"] = t[PLAN].map(late.groupby(train[PLAN]).mean())
        for cap in (1,3):
            t[f"cap{cap}"] = t[PLAN].map(positive.excess.clip(upper=cap).groupby(positive[PLAN]).mean())
        for name, estimator in [
            ("logit",LogisticRegression(max_iter=400)),
            ("forest",RandomForestClassifier(n_estimators=80,min_samples_leaf=35,random_state=7)),
            ("severe",HistGradientBoostingClassifier(max_iter=75,early_stopping=False,random_state=7)),
            ("risk",HistGradientBoostingClassifier(max_iter=75,early_stopping=False,random_state=7)),
            ("direct",HistGradientBoostingRegressor(max_iter=75,early_stopping=False,random_state=7)),
            ("conditional",HistGradientBoostingRegressor(max_iter=75,early_stopping=False,random_state=7))]:
            start = perf_counter()
            if name in ("direct","conditional"):
                mask = late if name=="conditional" else np.ones(len(train),bool)
                pred = estimator.fit(A[mask], train.excess[mask]).predict(C).clip(0,6)
                t[name] = pred
                if name=="conditional":
                    t["two_stage"] = pred*t.calibrated
                    pred = t.two_stage
                err = pred-test.excess
                rows.append(dict(fold=origin.date(),model=name,target="excess",mae=abs(err).mean(),
                                 rmse=np.sqrt((err**2).mean()),seconds=perf_counter()-start))
                continue
            k = 3 if name=="severe" else 1
            estimator.fit(A,train.excess.ge(k))
            v,p = [estimator.predict_proba(z)[:,1] for z in (B,C)]
            variants = [(name,v,p)]
            if name=="risk":
                iso = IsotonicRegression(out_of_bounds="clip").fit(v,cal.excess.gt(0))
                variants.append(("calibrated",iso.predict(v),iso.predict(p)))
            for label,q,r in variants:
                t[label] = r
                y = cal.excess.ge(k).to_numpy()
                threshold = min(np.arange(1,101)/100,
                                key=lambda h: ((q>=h)&~y).sum()+3*((q<h)&y).sum())
                truth = test.excess.ge(k)
                for rule,h in [("default",.5),("cost",threshold)]:
                    m = threshold_metrics(truth,r,h)
                    rows.append(dict(fold=origin.date(),model=label,target=f">={k}",rule=rule,
                                     **classification_metrics(truth,r),**m,cost=m["fp"]+3*m["fn"],
                                     seconds=perf_counter()-start))
        t["mean_late"] = t[PLAN].map(positive.groupby(PLAN).excess.mean())
        t["weighted"] = t.risk*t.mean_late
        predictions.append(t)
    pd.DataFrame(rows).to_csv(OUT/"model_comparison.csv",index=False)
    return pd.concat(predictions)


def review(data):
    rows = []
    for fold, part in data.groupby("fold"):
        for key in ("fifo","schedule","risk","logit","forest","weighted","direct","two_stage","severe","excess"):
            ranked = part if key=="fifo" else part.sort_values(key,ascending=False,kind="stable")
            group = ranked.groupby("day")
            selected = ranked[group.cumcount()<np.ceil(group.excess.transform("size")/10)]
            hits = selected.excess.ge(3).sum()
            rows.append(dict(fold=fold,policy=key,selected=len(selected),hits=hits,
                             precision3=hits/len(selected),recall3=hits/part.excess.ge(3).sum(),
                             days=selected.excess.sum(),cancellations=selected.cancelled.sum()))
    pd.DataFrame(rows).to_csv(OUT/"review_capacity.csv",index=False)


if __name__ == "__main__":
    start = perf_counter()
    data = benchmark(reproduce())
    for fraction in [.05,.1,.2]:
        groups = data.sort_values("excess",ascending=False).groupby("day")
        top = data.sort_values("excess",ascending=False)[groups.cumcount()<np.ceil(groups.excess.transform("size")*fraction)]
        print("full slots oracle",fraction,len(top),top.excess.mean(),top.excess.clip(upper=3).mean(),top.excess.ge(3).sum())
    print("warning eligible and hits",data[PLAN].ge(3).sum(),(data[PLAN].ge(3)&data.excess.ge(3)).sum())
    review(data)
    from pisdr.capacity import evaluate
    evaluate(data, OUT)
    print("elapsed seconds", perf_counter()-start)
    if sys.platform=="win32":
        import os
        import subprocess
        print("peak bytes",subprocess.check_output(["powershell","-NoProfile","-Command",
              f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64"],text=True).strip())
