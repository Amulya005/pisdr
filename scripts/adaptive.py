"""Run from project root, single-threaded BLAS. Export aggregates only."""
from collections import deque
from time import perf_counter
import tracemalloc
import numpy as np
import pandas as pd
from phase13 import folds, clock, PLAN, online, Limits, windows, SUCCESS, FEES, CAP, CHARGE, solve, value
from pisdr.continuation import forecasts, rollout

BASE = "none expected paced greedy abstain margin schedule static".split()
EXTRA = "adaptive shadow robust_future thin dense severity robust".split()


def synthetic(kind):
    rng = np.random.default_rng(712)
    for day in range(90):
        early = kind == "early" or (kind == "shift" and day < 45)
        n = rng.poisson(40)
        tick = np.sort(rng.choice([1,2,3,4], n, p=[.55,.25,.1,.1] if early else [.1,.1,.25,.55]))
        p = rng.uniform(.32,.94,n)
        duration = rng.integers(1,4,n)
        if kind == "shift" and day >= 45:
            duration[tick == 4] = 3
        d = duration*(rng.random(n)<p)
        rate = SUCCESS*p[:,None]*(5*np.minimum(duration[:,None],CAP)+1)
        prior = np.tile([.6*.63*6,.8*.63*11],(n,1))
        yield tick*360-20, np.full(n,2), rate, prior, rate, d


def historical():
    for fold in folds():
        for _, f in fold.groupby("day"):
            yield (clock(f), f[PLAN].to_numpy(), f[["r0","r1"]].to_numpy(),
                   f[["s0","s1"]].to_numpy(), f[["d0","d1"]].to_numpy(), f.excess.to_numpy())


def evaluate(stream):
    rng = np.random.default_rng(712)
    histories = {key:deque(maxlen=14) for key in ("standard","thin","dense")}
    for day,(minute,plan,rate,prior,direct,d) in enumerate(stream):
        tick, ok = windows(minute,plan,6)
        score = (rate-CHARGE)*ok
        start = perf_counter()
        tables = {k:forecasts(tick[idx],score[idx]) for k,idx in (
            ("standard",np.arange(len(d))),("thin",np.arange(0,len(d),2)),
            ("dense",np.repeat(np.arange(len(d)),2)))}
        prep = (perf_counter()-start)*1000
        choices = {}
        for policy in BASE+EXTRA:
            start = perf_counter()
            key = policy if policy in histories else "standard"
            if policy in ("margin","static","adaptive","shadow","robust_future","thin","dense"):
                a, cost = rollout(tick,score,histories[key],policy)
            else:
                inputs = {"schedule":prior,"severity":direct}.get(policy,rate)
                a = online(minute,plan,inputs,policy,Limits(reserve=policy=="paced"))
                cost = np.nan
            choices[policy] = a,cost,1000*(perf_counter()-start)
        for k in histories:
            histories[k].append(tables[k])
        # Outcomes and truth shocks are first used here.
        u = rng.random((len(d),1))
        shock = rng.random()
        days = np.minimum(d[:,None],CAP)
        late = d[:,None]>0
        for truth,m in {"nominal":1,"half":.5,"premium_out":[1,0],
                        "cluster":float(day//7%4 != 0),"zero":0}.items():
            prob = SUCCESS*np.array(m)
            net = prob*(5*days+late)-CHARGE
            oracle = solve(net*ok,6,24)
            bound = value(net,oracle)
            draw = (shock if truth=="cluster" else u)<prob
            for policy,(a,cost,ms) in {**choices,"oracle":(oracle,np.nan,np.nan)}.items():
                mask = a>=0
                take = np.flatnonzero(mask),a[mask]
                spent = sum(FEES[j] for j in a[mask])
                savings = value(net,a)
                assert spent<=24 and mask.sum()<=6 and ok[take].all() and savings<=bound+1e-8
                yield dict(day=day,truth=truth,policy=policy,orders=len(d),selected=mask.sum(),
                    spend=spent,forecast=value(rate-CHARGE,a),savings=savings,regret=bound-savings,
                    expected_days=value(prob*days,a),draw_days=value(draw*days,a),
                    draw_net=value(draw*(5*days+late)-CHARGE,a),failures=value(1-prob*late,a),
                    severe=(mask&(d>=3)).sum(),late_severe=(mask&(d>=3)&(minute>=1080)).sum(),
                    late_total=((d>=3)&(minute>=1080)).sum(),displaced=cost,ms=ms,prep_ms=prep)


def intervals(df):
    x = df[df.truth=="nominal"].pivot(index="day",columns="policy",values="savings")
    delta = x.adaptive.to_numpy()[:,None]-x[BASE].to_numpy()
    assert len(x)==270
    rng = np.random.default_rng(712)
    for b in (7,3,14):
        samples = []
        for _ in range(100):
            starts = rng.integers(90,size=(100,3,int(np.ceil(90/b)),1))
            ids = ((starts+np.arange(b))%90).reshape(100,3,-1)[:,:,:90]
            samples.append(delta[ids+np.arange(3)[None,:,None]*90].sum(axis=(1,2)))
        alpha = .025/len(BASE)
        limits = np.quantile(np.vstack(samples),[alpha,1-alpha],axis=0)
        for i,key in enumerate(BASE):
            yield dict(block=b,baseline=key,delta=delta[:,i].sum(),low=limits[0,i],
                       high=limits[1,i],**{f"fold{j+1}":v for j,v in enumerate(delta[:,i].reshape(3,90).sum(1))})


if __name__ == "__main__":
    start = perf_counter()
    results = []
    for name in ("historical","early","late","shift"):
        stream = historical() if name=="historical" else synthetic(name)
        df = pd.DataFrame(evaluate(stream))
        if name=="historical":
            pd.DataFrame(intervals(df)).to_csv("reports/adaptive_intervals.csv",index=False)
        g = df.groupby(["truth","policy"])
        out = g.sum(min_count=1).drop(columns="day")
        out["worst_day"] = g.savings.min()
        out["slot_fraction"] = out.selected/(6*g.size())
        out["budget_fraction"] = out.spend/(24*g.size())
        results.append(out.assign(stream=name))
        print(name, len(df), flush=True)
    pd.concat(results).to_csv("reports/adaptive_allocation_benchmark.csv")
    print("wall seconds",perf_counter()-start)
    tracemalloc.start()
    list(evaluate([next(synthetic("early"))]))
    print("one synthetic day peak traced bytes",tracemalloc.get_traced_memory()[1])
