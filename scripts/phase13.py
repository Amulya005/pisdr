"""Aggregate-only exploratory evaluation. See docs/phase13_protocol.md."""
import os
import subprocess
from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.isotonic import IsotonicRegression
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from phase7 import (partitions, orders, load_dataco, clean_dataco, load_config,
                    PLAN, KEY, OUT)
from pisdr.capacity import SUCCESS, CAP, FEES, solve
from pisdr.robust import Limits, online, windows, GRID, CHARGE, value, breakeven

METHODS = "none schedule greedy expected severity lower robust minimax cvar abstain mean prior".split()
TRUTH = {str(m):np.array([m,m]) for m in [0.,*GRID]}
TRUTH.update(premium_out=np.array([1.,0.]),basic_out=np.array([0.,1.]))


def clock(f):
    return (f.order_date.dt.hour*60+f.order_date.dt.minute).to_numpy()


def tune(cal):
    totals = []
    for factor in [.5,.75,1.,1.25]:
        total = 0
        for _,f in cal.groupby("day"):
            rate = f[["s0","s1"]].to_numpy()*factor
            a = online(clock(f),f[PLAN].to_numpy(),rate,"schedule",Limits())
            d = f.excess.to_numpy()[:,None]
            total += value(SUCCESS*(5*np.minimum(d,CAP)+(d>0))-CHARGE,a)
        totals.append(total)
    return [.5,.75,1.,1.25][np.argmax(totals)]


def folds():
    f = clean_dataco(load_dataco(load_config()["data"]["dataco_path"]))
    x = orders(f,np.zeros(len(f))).set_index(KEY)
    g = f.groupby(KEY)
    for col in ("Type","Market","Customer Segment","Shipping Mode"):
        x[col] = g[col].first()
    x["units"] = g["Order Item Quantity"].sum()
    x["total"] = g["Order Item Total"].sum()
    x["dow"] = x.day.dt.day_of_week
    x["month"] = x.day.dt.month
    x = x.reset_index().sort_values(["order_date",KEY])
    for date in ["2016-06-04","2016-09-02","2016-12-01"]:
        train,cal,test = [z.copy() for z in partitions(x,pd.Timestamp(date))]
        prep = ColumnTransformer([
            ("num",StandardScaler(),["units","total"]),
            ("cat",OneHotEncoder(handle_unknown="ignore",sparse_output=False),
             [PLAN,"dow","month","Type","Market","Customer Segment","Shipping Mode"])])
        A = prep.fit_transform(train)
        B,C = prep.transform(cal),prep.transform(test)
        params = dict(max_iter=75,early_stopping=False,random_state=7)
        model = HistGradientBoostingClassifier(**params).fit(A,train.excess.gt(0))
        iso = IsotonicRegression(out_of_bounds="clip").fit(model.predict_proba(B)[:,1],cal.excess.gt(0))
        test["p"] = iso.predict(model.predict_proba(C)[:,1])
        test["severe"] = HistGradientBoostingClassifier(**params).fit(
            A,train.excess.ge(3)).predict_proba(C)[:,1]
        for z in (cal,test):
            z["prior"] = z[PLAN].map(train.excess.gt(0).groupby(train[PLAN]).mean())
        pos = train[train.excess>0]
        for j,cap in enumerate(CAP):
            means = pos.excess.clip(upper=cap).groupby(pos[PLAN]).mean()
            for z in (cal,test):
                z[f"s{j}"] = SUCCESS[j]*z.prior*(5*z[PLAN].map(means)+1)
            test[f"r{j}"] = SUCCESS[j]*test.p*(5*test[PLAN].map(means)+1)
            direct = HistGradientBoostingRegressor(**params).fit(
                A,train.excess.clip(upper=cap)).predict(C).clip(0,cap)
            test[f"d{j}"] = SUCCESS[j]*(5*direct+test.p)
        test["tune"] = tune(cal)
        test["fold"] = date
        yield test


def simulate(day, f, rng):
    minutes,plan = clock(f),f[PLAN].to_numpy()
    d = f.excess.to_numpy()[:,None]
    days = np.minimum(d,CAP)
    late = d>0
    rate = f[["r0","r1"]].to_numpy()
    prior = f[["s0","s1"]].to_numpy()
    direct = f[["d0","d1"]].to_numpy()
    observed = SUCCESS*(5*days+late)
    truth = dict(TRUTH)
    truth["weekly_out"] = np.ones(2)*int((day-pd.Timestamp("2016-06-04")).days//7%4!=0)
    truth["long_delay_out"] = (d<3)*np.ones(2)
    shock = rng.random()
    for hours in (6,0,1,24):
        ok = windows(minutes,plan,hours)[1]
        oracle = {}
        for scenario,m in truth.items():
            utility = observed*m-CHARGE
            oracle[scenario] = value(utility,solve(utility*ok,6,24))
        policies = METHODS if hours==6 else ["expected","greedy","schedule","cvar"]
        for method in policies+(["paced"] if hours else []):
            inputs = {"schedule":prior*f.tune.iloc[0],"prior":prior,"severity":direct}.get(method,rate)
            start = perf_counter()
            a = online(minutes,plan,inputs,method,Limits(hours=hours,reserve=method=="paced"))
            elapsed = perf_counter()-start
            idx = np.flatnonzero(a>=0)
            take = idx,a[idx]
            fees = np.array(FEES)[a[idx]]
            assert len(idx)<=6 and fees.sum()<=24 and ok[take].all()
            actual = observed[take].sum()
            row = dict(day=day,fold=f.fold.iloc[0],hours=hours,policy=method,
                       orders=len(f),selected=len(idx),premium=(a==1).sum(),fees=fees.sum(),
                       expired=(~ok[:,1] & (plan>=1)).sum(),hits=(d[idx]>=3).sum(),
                       predicted=value(rate-CHARGE,a),gross=actual,seconds=elapsed,
                       threshold_sum=breakeven(rate)[take].sum())
            for name,m in truth.items():
                p = (SUCCESS*m*np.ones_like(days))[take]
                saved = days[take]*p
                failed = 1-p*late[idx,0]
                savings = 5*saved.sum()-fees.sum()-failed.sum()
                yield dict(**row,truth=name,savings=savings,regret=oracle[name]-savings,
                           failures=failed.sum(),wasted_fees=fees@failed,days=saved.sum(),
                           resolved=(p*((d[idx,0]>0)&(d[idx,0]<=CAP[a[idx]]))).sum(),
                           common_draw=value((5*days+late)*(shock<SUCCESS*m)-CHARGE,a))


# Only extensive measures belong here. Configuration is part of the key.
ADDITIVE = ("orders", "selected", "premium", "fees", "expired", "hits",
            "predicted", "gross", "seconds", "threshold_sum", "savings",
            "regret", "failures", "wasted_fees", "days", "resolved", "common_draw")


def aggregate_daily(df, *, by_fold=False):
    """Aggregate one daily decision per policy, truth and decision interval."""
    keys = ["fold", "policy", "truth", "hours"] if by_fold else ["hours", "policy", "truth"]
    if df.duplicated([*keys, "day"]).any():
        raise ValueError("Duplicate daily scenario")
    grouped = df.groupby(keys)
    agg = grouped[list(ADDITIVE)].sum()
    attempts = agg.selected.where(agg.selected > 0)
    agg["threshold_sum"] /= attempts
    agg = agg.rename(columns={"threshold_sum": "forecast_threshold"})
    agg["abstention"] = 1 - agg.selected / agg.orders
    agg["unused_slots"] = Limits().slots * grouped.size() - agg.selected
    agg["break_even"] = (agg.fees + agg.selected) / agg.gross.where(agg.gross > 0)
    agg["days_per_attempt"] = agg.days / attempts
    agg["worst_day"] = grouped.savings.min()
    return agg


def summarize(df):
    agg = aggregate_daily(df)
    agg.to_csv(OUT/"robust_policy_comparison.csv")
    base = df[df.hours==6]
    rows = []
    for name,block in [("grid",base[base.truth.isin(map(str,GRID))]),("nominal",base[base.truth=="1.0"])]:
        daily = block.pivot_table(index="day",columns="policy",values="savings")
        weekly = daily.groupby(daily.index.to_period("W")).sum()
        weights = np.random.default_rng(13).multinomial(len(weekly),np.ones(len(weekly))/len(weekly),5000)
        for ref in ["cvar","expected","mean"]:
            diff = weekly.rsub(weekly[ref],axis=0)
            low,high = np.percentile(weights@diff.to_numpy(),[2.5,97.5],axis=0)
            for policy,l,h in zip(weekly.columns,low,high):
                rows.append(dict(scenario=name,ref=ref,other=policy,total=daily[policy].sum(),
                                 delta=diff[policy].sum(),low=l,high=h))
        print(name,daily.sum().round(2).to_dict())
    pd.DataFrame(rows).to_csv(OUT/"phase13_intervals.csv",index=False)
    aggregate_daily(base, by_fold=True).to_csv(OUT/"phase13_folds.csv")


def main():
    start = perf_counter()
    rng = np.random.default_rng(13)
    logs,within = [],[]
    for test in folds():
        print(test.fold.iloc[0],test.tune.iloc[0],flush=True)
        for k,g in test.groupby(PLAN):
            severe = g.excess.ge(3)
            within.append(dict(fold=g.fold.iloc[0],plan=k,n=len(g),hits=severe.sum(),
                               prior=brier_score_loss(g.excess.gt(0),g.prior),
                               ml=brier_score_loss(g.excess.gt(0),g.p),base_ap=severe.mean(),
                               ap=average_precision_score(severe,g.severe) if severe.any() else np.nan))
        for day,f in test.groupby("day"):
            logs.extend(simulate(day,f,rng))
    pd.DataFrame(within).to_csv(OUT/"within_schedule.csv",index=False)
    summarize(pd.DataFrame(logs))
    for n in (15,60,240):
        rate = rng.uniform(0,12,(n,2))
        for method in ("expected","greedy","robust","minimax"):
            t = perf_counter()
            for _ in range(5):
                online(np.arange(n),np.full(n,2),rate,method,Limits(n//10,4*(n//10),24))
            print(n,method,round((perf_counter()-t)*200,3))
    print("seconds",perf_counter()-start)
    if os.name=="nt":
        print("peak bytes",subprocess.check_output(["powershell","-NoProfile","-Command",
              f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64"],text=True).strip())


if __name__=="__main__":
    main()
