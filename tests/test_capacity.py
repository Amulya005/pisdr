from itertools import product
import numpy as np
import pandas as pd
import pytest
from pisdr.capacity import Scenario, solve, replay, FEES
from pisdr.delay_audit import PLAN


@pytest.mark.parametrize("slots,budget", [(0,9),(2,0),(1,5),(3,7),(3,15)])
def test_solver_matches_enumeration(slots,budget):
    scores = np.array([[3,6],[2,8],[-1,-2],[3,4]])
    def feasible(a):
        return sum(i>=0 for i in a)<=slots and sum(FEES[i] for i in a if i>=0)<=budget
    def value(a):
        return sum(scores[k,i] for k,i in enumerate(a) if i>=0)
    choice = solve(scores,slots,budget)
    assert feasible(choice)
    assert value(choice)==max(value(a) for a in product((-1,0,1),repeat=4) if feasible(a))


@pytest.mark.parametrize("args",[{"fraction":0},{"funds":2.5},{"wait":-1},{"effectiveness":1.1}])
def test_validation(args):
    with pytest.raises(ValueError):
        Scenario(**args)


def test_cancellation_and_window():
    day = pd.Timestamp("2017-01-01")
    f = pd.DataFrame({key:[1.] for key in
                      "risk mean_late prior logit forest calibrated cap1 cap3 schedule weighted direct conditional two_stage severe".split()})
    f = f.assign(day=day,order_date=day,fold=day,excess=0,cancelled=True)
    f[PLAN] = 2
    def policy(wait):
        return next(r for r in replay(day,f,Scenario(wait=wait),np.array([0.])) if r["policy"]=="expected_cost")
    assert policy(0)["failed"]==1
    assert policy(0)["simulated_cost"]==3
    assert policy(25)["selected"]==0
    f["excess"],f["cancelled"] = 3,False
    assert policy(0)["simulated_days"]==1
    assert policy(0)["regret"]>=0



def test_rolling_embargo():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "scripts" / "phase7.py"
    spec = importlib.util.spec_from_file_location("phase7",path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    frame = pd.DataFrame({"day":pd.date_range("2016-01-01", periods=240)})
    train,cal,test = module.partitions(frame,frame.day.iloc[130])
    assert len(cal)==60 and len(test)==90
    assert (cal.day.min()-train.day.max()).days==8
    assert (test.day.min()-cal.day.max()).days==8
