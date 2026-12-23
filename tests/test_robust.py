from itertools import product
import numpy as np
import pytest
from pisdr.robust import (Limits, online, windows, choose, scenario_choice,
                          value, breakeven, GRID, CHARGE)


@pytest.mark.parametrize("method",["robust","minimax","cvar","lower","expected","mean"])
@pytest.mark.parametrize("budget",[0,4,7,12])
def test_exact_objectives(method,budget):
    rate = np.array([[4,10],[2,9],[5,10],[3,6.]])
    eligible = np.array([[1,1],[0,1],[1,0],[0,0]],bool)
    feasible = [np.array(a) for a in product([-1,0,1],repeat=4)
                if sum(i>=0 for i in a)<=2 and sum([2,5][i] for i in a if i>=0)<=budget
                and all(i<0 or eligible[k,i] for k,i in enumerate(a))]
    scenarios = GRID[:,None,None]*rate-CHARGE
    if method=="robust":
        scenarios = np.array([[.5,1],[1,.5],[.75,.75]])[:,None,:]*rate-CHARGE
    def totals(a):
        return np.array([value(s,a) for s in scenarios])
    best = np.max([totals(a) for a in feasible],axis=0)
    def utility(a):
        v = totals(a)
        return dict(robust=v.min(),minimax=(v-best).min(),cvar=np.sort(v)[:2].mean(),
                    lower=v[1],expected=v[-2],mean=v.mean())[method]
    selected = choose(method,rate,eligible,2,budget)
    assert any(np.array_equal(selected,a) for a in feasible)
    assert utility(selected)==pytest.approx(max(map(utility,feasible)))


@pytest.mark.parametrize("hours",[0,1,6,24])
def test_prefix(hours):
    m = np.array([1,30,361,720,1081,1439])
    rate = np.array([[6.,8.]]*len(m))
    cfg = Limits(2,7,hours)
    a = online(m,np.full(len(m),2),rate,"expected",cfg)
    tick,_ = windows(m,np.full(len(m),2),hours)
    for end in np.unique(tick):
        mask = tick<=end
        b = online(m[mask],np.full(mask.sum(),2),rate[mask],"expected",cfg)
        np.testing.assert_array_equal(b,a[mask])


def test_expiry_and_break_even():
    _,ok = windows(np.array([59,60,61]),np.ones(3),1)
    assert ok[:,1].tolist()==[False,True,False]
    np.testing.assert_allclose(breakeven(np.array([[0.,12.]])),[[np.inf,.5]])
    with pytest.raises(ValueError):
        Limits(hours=5)
    with pytest.raises(ValueError):
        online(np.array([2,1]),np.ones(2),np.ones((2,2)),"expected",Limits())



def test_pacing_and_invalid_inputs():
    m = np.array([30,90,750,1439])
    plan = np.full(4,2)
    rate = np.full((4,2),10.)
    a = online(m,plan,rate,"paced",Limits(2,4,6,True))
    assert (a[:2]>=0).sum()<=1 and (a>=0).sum()<=2
    with pytest.raises(ValueError):
        online(m,plan,rate,"typo",Limits())
    rate[0,0] = np.nan
    with pytest.raises(ValueError):
        online(m,plan,rate,"expected",Limits())
