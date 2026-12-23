from itertools import product
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pisdr.product import app, plan, Workload, Settings
from pisdr.continuation import decide, frontier, forecasts, rollout, FEES
from pisdr.robust import value

REPORT = Path(__file__).resolve().parents[1]/"reports"


def test_terminal_exhaustive():
    future = frontier(np.array([[1.,5.],[3.,3.]]))[0]
    scores = np.array([[2.,4.],[1.,4.],[1.,6.]])
    for s,b in product(range(4),range(11)):
        def evaluate(a):
            n = sum(j>=0 for j in a)
            cost = sum(FEES[j] for j in a if j>=0)
            if n>s or cost>b:
                return -np.inf
            return value(scores,np.array(a))+future[s-n,b-cost]
        best = max(evaluate(a) for a in product([-1,0,1],repeat=len(scores)))
        assert evaluate(decide(scores,s,b,future)) == best


def test_irreversible_prefix():
    history = [forecasts(np.full(6,1440),np.tile([0.,5.],(6,1)))]
    tick = np.repeat([360,1440],6)
    scores = np.tile([.1,1.],(12,1))
    for policy in ("adaptive","robust_future","static","shadow"):
        before = rollout(tick,scores,history,policy)[0][:6]
        after = rollout(tick[:6],scores[:6],history,policy)[0]
        np.testing.assert_array_equal(before,after)
    assert sum(rollout(tick,scores,history,"adaptive")[0][:6]==1)==0
    with pytest.raises(ValueError):
        rollout(tick[::-1],scores,history,"adaptive")


def test_archived_baselines():
    x = pd.read_csv(REPORT/"adaptive_allocation_benchmark.csv")
    assert len(x)==320 and not x.duplicated(["stream","truth","policy"]).any()
    assert (x.regret>=-1e-8).all() and x.slot_fraction.between(0,1).all()
    assert x.budget_fraction.between(0,1).all()
    h = x.query("stream=='historical' and truth=='nominal'").set_index("policy")
    old = pd.read_csv(REPORT/"robust_policy_comparison.csv")
    old = old[(old.hours==6)&(old.truth=="1.0")].set_index("policy")
    for p in ("expected","greedy","schedule","paced","abstain","severity"):
        assert h.loc[p,"savings"]==pytest.approx(old.loc[p,"savings"],abs=1e-8,rel=0)
    intervals = pd.read_csv(REPORT/"adaptive_intervals.csv")
    for row in intervals.itertuples():
        assert row.delta==pytest.approx(h.loc["adaptive","savings"]-h.loc[row.baseline,"savings"])
        assert row.delta==pytest.approx(row.fold1+row.fold2+row.fold3)
    assert h.loc["adaptive","late_severe"]==58 and h.loc["paced","late_severe"]==112


@pytest.mark.parametrize("interval",[0,1,6,24])
def test_timeline(interval):
    result = plan(Workload(settings=Settings(interval=interval)))
    for item in result.tradeoffs:
        assert sum(row.net for row in item.timeline)==pytest.approx(item.savings,abs=1e-12,rel=0)
        assert 36-item.timeline[-1].funds_left==item.spend
        assert sum(row.attempts for row in item.timeline)==9-item.timeline[-1].slots_left
        assert all(min(row.funds_left,row.slots_left)>=0 for row in item.timeline)


def test_safe_correlation(caplog):
    client = TestClient(app)
    with caplog.at_level("INFO",logger="uvicorn.error"):
        responses = [client.post("/simulate",json={"private":"secret-input"}),
                     client.post("/simulate",content=b"x"*65537)]
    assert [r.status_code for r in responses]==[422,413]
    ids = {r.headers["x-request-id"] for r in responses}
    assert len(ids)==2 and all(i in caplog.text for i in ids)
    assert "secret-input" not in caplog.text


def test_monitor_and_public_decision_text():
    forecasts = pd.read_csv(REPORT/"advanced_model_comparison.csv")
    assert len(forecasts)==18
    assert forecasts.groupby(["task","model"]).orders.sum().eq(15396).all()
    mean = forecasts.query("task=='mean'").groupby("model").rmse.mean()
    assert round(mean.schedule,3)==.894 and round(mean.calendar_basket,3)==.901
    q = forecasts.query("task=='q90'").groupby("model").pinball90.mean()
    assert q.schedule < min(q.basket,q.calendar_basket)
    totals = pd.read_csv(REPORT/"adaptive_allocation_benchmark.csv")
    historical = totals.query("stream=='historical' and truth=='nominal'").set_index("policy")
    assert round(historical.loc["adaptive","savings"],1)==2080.2
    assert round(historical.loc["paced","savings"],1)==2025.4
    bounds = pd.read_csv(REPORT/"adaptive_intervals.csv").query("block==7 and baseline=='paced'").iloc[0]
    assert (round(bounds.low,2),round(bounds.high,2))==(-258.45,355.51)


def test_normal_batch_cash_flow_independent():
    # Closed-form normal dashboard example. Reconstruct all three objective totals.
    plans = plan(Workload(settings=Settings())).tradeoffs
    for item, counts, money, net in zip(plans,
            [[3,4,0,0],[9,0,0,0],[1,2,2,1]],
            [[21,1,1,1],[3,3,3,3],[31,21,11,6]],
            [[3.808,8.152,0,0],[-8.864,0,0,0],[2.32,5.28,6.048,3.344]],strict=True):
        assert [r.attempts for r in item.timeline]==counts
        assert [r.funds_left for r in item.timeline]==money
        assert [r.net for r in item.timeline]==pytest.approx(net,abs=1e-12,rel=0)
