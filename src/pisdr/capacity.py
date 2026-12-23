"""Order-level multiple choice planning and matched retrospective evaluation."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .delay_audit import PLAN

FEES = (2, 5)
SUCCESS = np.array([.6, .8])
CAP = np.array([1, 3])


@dataclass(frozen=True)
class Scenario:
    fraction: float = .1
    funds: int = 4
    wait: int = 0
    effectiveness: float = 1.

    def __post_init__(self):
        if not (0 < self.fraction <= 1 and 0 <= self.effectiveness <= 1):
            raise ValueError("Invalid capacity or success multiplier")
        if any(type(v) is not int or v < 0 for v in (self.wait,self.funds)):
            raise ValueError("Nonnegative integer hours and funds required")


def solve(scores, slots, budget, *, fees=FEES):
    """Exact additive utility maximum. Nonpositive choices may be skipped."""
    scores = np.asarray(scores,float)
    if scores.ndim != 2 or scores.shape[1]!=2 or not np.isfinite(scores).all():
        raise ValueError("Need two finite scores per order")
    if any(type(v) is not int or v<0 for v in (slots,budget)):
        raise ValueError("Invalid bounds")
    slots = min(slots,len(scores))
    if len(fees)!=2 or any(type(f) is not int or f<=0 for f in fees):
        raise ValueError("Two positive integer fees required")
    budget = min(budget,max(fees)*slots)
    dp = np.zeros((slots+1,budget+1))
    trace = np.zeros((len(scores),*dp.shape),np.int8)
    for i,row in enumerate(scores):
        prev = dp.copy()
        for j,fee in enumerate(fees):
            if row[j]<=0 or fee>budget:
                continue
            value = prev[:-1,:-fee]+row[j]
            current = dp[1:,fee:]
            trace[i,1:,fee:][value>current] = j+1
            np.maximum(current,value,out=current)
    pick = np.full(len(scores),-1)
    for i in reversed(range(len(scores))):
        action = trace[i,slots,budget]-1
        if action>=0:
            pick[i] = action
            slots -= 1
            budget -= fees[action]
    return pick


def ranked(score, eligible, slots, budget, ratio=None):
    """Fixed premium-first fallback for screens, or greedy utility per fee."""
    pick = np.full(len(score),-1)
    choices = ((i,j) for i in np.argsort(-score,kind="stable") for j in (1,0))
    if ratio is not None:
        choices = (divmod(k,2) for k in np.argsort(-ratio.ravel(),kind="stable"))
    for i,j in choices:
        if not slots:
            break
        if (pick[i]<0 and eligible[i,j] and FEES[j]<=budget
                and (ratio is None or ratio[i,j]>0)):
            pick[i] = j
            budget -= FEES[j]
            slots -= 1
    return pick


def plans(features, eligible, slots, budget):
    """Booking-only inputs. No observed outcomes required."""
    p = features.calibrated.to_numpy()[:,None]
    mu = features[["cap1","cap3"]].to_numpy()
    service = p*mu*SUCCESS
    net = 5*service-FEES-(1-p*SUCCESS)
    disagreement = features[["risk","logit","forest"]].to_numpy().std(axis=1)[:,None]
    result = {"none":np.full(len(p),-1)}
    for key in ("fifo","schedule","risk","weighted","direct","conditional","two_stage","severe"):
        score = np.zeros(len(p)) if key=="fifo" else features[key].to_numpy()
        result[key] = ranked(score,eligible,slots,budget)
    result["greedy"] = ranked(p[:,0],eligible,slots,budget,net/FEES)
    for key,score in {
        "expected_cost":net, "robust":net-disagreement*SUCCESS*(5*mu+1),
        "service":service, "balanced":net+5*service,
        "schedule_cost":features.prior.to_numpy()[:,None]*SUCCESS*(5*mu+1)-FEES-1,
        "raw":features.risk.to_numpy()[:,None]*SUCCESS*(5*mu+1)-FEES-1,
        "no_failure":5*service-FEES,
        "one_option":net*np.array([1,0]),
    }.items():
        result[key] = solve(score*eligible,slots,budget)
    return result,service,net


def replay(day, frame, cfg, draws):
    n = len(frame)
    slots = int(np.ceil(cfg.fraction*n))
    budget = cfg.funds*slots
    deadline = frame.order_date+pd.to_timedelta(frame[PLAN],unit="D")
    remaining = (deadline-day-pd.Timedelta(days=1,hours=cfg.wait)).dt.total_seconds()/3600
    eligible = remaining.to_numpy()[:,None] >= [0,24]
    picks,service,net = plans(frame.drop(columns=["excess","cancelled"]),eligible,slots,budget)
    d = frame.excess.to_numpy()
    possible = np.minimum(d[:,None],CAP)
    prob = SUCCESS*cfg.effectiveness
    realized = possible*(draws[:,None]<prob)
    gain = 5*possible*prob-FEES-(1-(d[:,None]>0)*prob)
    oracle = solve(gain*eligible, slots,budget)
    picks["hindsight"] = oracle
    def total(values, actions):
        idx = np.flatnonzero(actions>=0)
        return values[idx,actions[idx]].sum()
    best = total(gain,oracle)
    ceiling = total(possible*prob,solve(possible*prob*eligible,slots,budget))
    base = 5*d.sum()
    for name,actions in picks.items():
        chosen = actions>=0
        saved = total(realized,actions)
        spend = np.array(FEES)[actions[chosen]].sum()
        failed = chosen.sum()-total(realized>0,actions)
        yield dict(day=day,fold=frame.fold.iloc[0],policy=name,slots=slots,
                   orders=n,severe_total=(d>=3).sum(),late_total=(d>0).sum(),
                   selected=chosen.sum(),premium=(actions==1).sum(),spend=spend,
                   cancellations=frame.cancelled.to_numpy()[chosen].sum(),
                   late=(d[chosen]>0).sum(),hits=(d[chosen]>=3).sum(),excess=d[chosen].sum(),
                   forecast_days=total(service,actions),expected_cost=5*(frame.calibrated*frame.mean_late).sum()-total(net,actions),
                   simulated_days=saved,failed=failed,simulated_cost=base-5*saved+spend+failed,
                   mean_sim_days=total(possible*prob,actions),mean_sim_cost=base-total(gain,actions),
                   service_ceiling=ceiling,regret=best-total(gain,actions))


def evaluate(data,out):
    results,intervals = [],[]
    for cfg in (Scenario(),Scenario(.05),Scenario(.2),Scenario(funds=2),Scenario(funds=5),
                Scenario(wait=12),Scenario(wait=24),Scenario(effectiveness=.5)):
        rng = np.random.default_rng(42)
        daily = pd.DataFrame(row for day,f in data.groupby("day")
                             for row in replay(day,f,cfg,rng.random(len(f))))
        if cfg==Scenario():
            daily.groupby(["fold","policy"]).sum(numeric_only=True).to_csv(out/"policy_folds.csv")
            for metric in ("mean_sim_cost","mean_sim_days","hits","excess"):
                table = daily.pivot(index="day",columns="policy",values=metric)
                weeks = table.groupby(table.index.to_period("W")).sum()
                delta = weeks.sub(weeks.expected_cost,axis=0)
                weights = rng.multinomial(len(weeks),np.ones(len(weeks))/len(weeks),3000)
                bounds = np.percentile(weights@delta.to_numpy(),[2.5,97.5],axis=0)
                for name,value,lo,hi in zip(delta.columns,delta.sum(),*bounds):
                    intervals.append(dict(metric=metric,policy=name,difference=value,low=lo,high=hi))
        agg = daily.groupby("policy").sum(numeric_only=True)
        for col,value in vars(cfg).items():
            agg[col] = value
        agg["precision3"] = agg.hits/agg.selected
        agg["recall3"] = agg.hits/agg.severe_total
        agg["precision"] = agg.late/agg.selected
        agg["recall"] = agg.late/agg.late_total
        agg["days_per_action"] = agg.mean_sim_days/agg.selected
        results.append(agg)
    pd.concat(results).to_csv(out/"recovery_policy_comparison.csv")
    pd.DataFrame(intervals).to_csv(out/"paired.csv",index=False)
