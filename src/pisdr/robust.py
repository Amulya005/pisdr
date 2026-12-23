"""Online decisions. Inputs are forecasts and booking information only."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from .capacity import solve, ranked, SUCCESS, FEES

GRID = np.array([.25,.5,.75,1,1.25])
CHARGE = np.array(FEES)+1


@dataclass(frozen=True)
class Limits:
    slots: int = 6
    budget: int = 24
    hours: int = 6
    reserve: bool = False

    def __post_init__(self):
        if any(type(v)!=int or v<0 for v in (self.slots,self.budget,self.hours)):
            raise ValueError("Integer limits required")
        if type(self.reserve)!=bool:
            raise ValueError("Expected boolean reserve")
        if self.hours and 24%self.hours:
            raise ValueError("Interval must divide the day")


def breakeven(rate):
    """Multiplier required to cover the fee and unsuccessful-attempt cost."""
    return np.divide(CHARGE,rate,out=np.full(np.shape(rate),np.inf),where=rate>0)


def value(scores, pick):
    i = np.flatnonzero(pick>=0)
    return scores[i,pick[i]].sum()


def scenario_choice(scores, eligible, slots, budget, regret=False):
    """Binary maximin or minimax regret over joint scenarios."""
    n = len(eligible)
    offsets = np.zeros(len(scores))
    if regret:
        offsets = np.array([value(s,solve(s*eligible,slots,budget)) for s in scores])
    # Minimize z subject to offset_s - utility_s <= z.
    A = np.vstack([np.repeat(np.eye(n),2,axis=1), np.ones(2*n), np.tile(FEES,n),
                   -scores.reshape(len(scores),-1)])
    A = np.column_stack([A,np.r_[np.zeros(n+2),-np.ones(len(scores))]])
    rhs = np.r_[np.ones(n),slots,budget,-offsets]
    result = milp(np.r_[np.zeros(2*n),1],integrality=np.r_[np.ones(2*n),0],
                  bounds=Bounds(np.r_[np.zeros(2*n),-np.inf],np.r_[eligible.ravel(),np.inf]),
                  constraints=LinearConstraint(A,-np.inf,rhs),options={"mip_rel_gap":0})
    if not result.success:
        raise RuntimeError(result.message)
    x = result.x[:-1].reshape(n,2)
    return np.where(x.max(axis=1)>.5,x.argmax(axis=1),-1)


def choose(method, rate, ok, slots, budget):
    if method=="none" or not slots or budget<2 or not ok.any():
        return np.full(len(rate),-1)
    nominal = rate-CHARGE
    if method=="greedy":
        return ranked(rate[:,0],ok,slots,budget,nominal/FEES)
    if method=="minimax":
        # Regret is convex in a common multiplier, hence maximal at an endpoint.
        return scenario_choice(GRID[[0,-1],None,None]*rate-CHARGE,ok,slots,budget,True)
    if method=="robust":
        factors = np.array([[.5,1.],[1.,.5],[.75,.75]])
        return scenario_choice(factors[:,None,:]*rate-CHARGE,ok,slots,budget)
    # A common multiplier orders all portfolio outcomes identically.
    multiplier = {"lower":.5,"cvar":GRID[:2].mean(),"mean":GRID.mean()}.get(method,1.)
    score = multiplier*rate-CHARGE
    if method=="abstain":
        score = np.where(score>=1,score,0)
    return solve(score*ok,slots,budget)


def windows(minutes, plan, hours):
    tick = np.ceil(minutes/(hours*60))*hours*60 if hours else minutes
    remaining = plan*1440-(tick-minutes)
    return tick,remaining[:,None]>=np.array([0,1440])


def online(minutes, plan, rate, method, cfg):
    methods = {"expected","greedy","minimax","robust","lower","cvar","mean","abstain",
               "schedule","prior","severity","none","paced"}
    if method not in methods:
        raise ValueError("Unknown policy")
    if (minutes.ndim!=1 or plan.shape!=minutes.shape or rate.shape!=(len(minutes),2)
            or not np.isfinite(minutes).all() or not np.isfinite(plan).all()
            or not np.isfinite(rate).all() or (plan<0).any() or (rate<0).any()):
        raise ValueError("Invalid booking inputs")
    if (np.diff(minutes)<0).any() or (minutes<0).any() or (minutes>=1440).any():
        raise ValueError("Inputs must be chronological within one day")
    tick,ok = windows(minutes,plan,cfg.hours)
    result = np.full(len(minutes),-1)
    used = spent = 0
    # Only the current closed interval enters each irrevocable choice.
    for t in np.unique(tick):
        idx = np.flatnonzero(tick==t)
        fraction = t/1440 if cfg.reserve else 1
        slots = int(np.ceil(cfg.slots*fraction))-used
        funds = int(np.ceil(cfg.budget*fraction))-spent
        if used>=cfg.slots or cfg.budget-spent<2:
            break
        decision = choose(method,rate[idx],ok[idx],slots,funds)
        result[idx] = decision
        used += (decision>=0).sum().item()
        spent += np.array(FEES)[decision[decision>=0]].sum().item()
    return result
