import csv
import io
from itertools import product
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from pisdr.capacity import solve
from pisdr.product import app, api

client = TestClient(app)
template = (Path(__file__).parents[1]/"frontend/public/template.csv").read_bytes()


def run(**settings):
    response = client.post("/simulate",json={"settings":settings})
    assert response.status_code==200
    return response.json()


@pytest.mark.parametrize("prices",[(1,2),(6,3),(20,1)])
def test_custom_fees_exact(prices):
    scores = np.array([[6,8],[5,8],[1,5],[1,11]])
    a = solve(scores,3,8,fees=prices)
    def total(choices):
        return sum(scores[i,j] for i,j in enumerate(choices) if j>=0)
    assert total(a)==max(total(x) for x in product([-1,0,1],repeat=4)
                         if sum(i>=0 for i in x)<=3 and sum(prices[i] for i in x if i>=0)<=8)


@pytest.mark.parametrize("kwargs",[{"budget":0},{"slots":0},{"wait":72},{"budget":200,"slots":30},
                                    {"premium":1,"basic":9,"interval":0},{"objective":"margin"},
                                    {"outage":"premium","adapt":True},{"objective":"service"}])
def test_plan(kwargs):
    r = run(**kwargs)
    assert r["attempts"]<=kwargs.get("slots",9)
    assert r["spend"]<=kwargs.get("budget",36)
    assert sum(a["savings"] for a in r["rows"])==pytest.approx(r["savings"])
    assert all(t["spend"]<=kwargs.get("budget",36) for t in r["tradeoffs"])
    assert r["curve"][0]["savings"]==-r["downside"]
    if r["threshold"]:
        assert r["threshold"]*(r["savings"]+r["downside"])==pytest.approx(r["downside"])


def test_stress_only_vs_replanning():
    a,b = run(),run(effectiveness=0)
    assert [x["action"] for x in a["rows"]]==[x["action"] for x in b["rows"]]
    assert b["failed"]==a["attempts"]
    assert run(effectiveness=0,adapt=True)["attempts"]==0


@pytest.mark.parametrize("settings",[{"budget":201},{"slots":31},{"premium":0},{"interval":9},
                                     {"effectiveness":101},{"actual":4},{"adapt":"false"}])
def test_bounds(settings):
    assert client.post("/simulate",json={"settings":settings}).status_code==422


def test_private_csv():
    res = client.post("/batch",content=template)
    assert res.status_code==200 and len(res.json())==1
    for content in [b"customer_id\nsecret",b"\xff",template.replace(b"DEBIT",b"secret@example.com"),
                    template+template.splitlines(keepends=True)[1]*50]:
        response = client.post("/batch",content=content)
        assert response.status_code==422 and "secret" not in response.text
    assert client.post("/batch",content=b"x"*65537).status_code==413


def test_no_model(monkeypatch,tmp_path):
    monkeypatch.setenv("PISDR_ARTIFACT_DIR",str(tmp_path))
    assert client.get("/ready").json()=={"ready":True,"prediction":False}
    batch = client.post("/batch",content=template).json()
    res = client.post("/simulate",json={"settings":{},"bookings":batch})
    assert res.status_code==503 and str(tmp_path) not in res.text
    assert run()["orders"]==36
