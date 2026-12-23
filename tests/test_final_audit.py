"""Reconstruct financial and service aggregates from individual decisions."""
import csv
import json
import math
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from pisdr.product import app

ROOT = Path(__file__).resolve().parents[1]
DEMO = json.loads((ROOT / "frontend/public/demo.json").read_text(encoding="utf-8-sig"))
CLIENT = TestClient(app)


def assert_fixture(actual, expected, path="result"):
    """Require identical JSON structure and types, allowing only float roundoff."""
    assert type(actual) is type(expected), path
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys(), path
        for key in expected:
            assert_fixture(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert len(actual) == len(expected), path
        for i, (a, b) in enumerate(zip(actual, expected)):
            assert_fixture(a, b, f"{path}[{i}]")
    elif isinstance(expected, float):
        assert math.isfinite(actual) and math.isfinite(expected), path
        assert actual == pytest.approx(expected, abs=1e-12, rel=0), path
    else:
        assert actual == expected, path


def test_roundoff_only():
    expected = {"rows": [{"ref": 1, "action": "Hold", "risk": 0.5}], "ok": True}
    assert_fixture({"rows": [dict(expected["rows"][0], risk=0.5+5e-13)], "ok": True}, expected)
    for change in ({"ref": 1.0}, {"ref": True}, {"ref": 2}, {"action": "Basic"},
                   {"risk": 0.5+2e-12}, {"extra": None}):
        with pytest.raises(AssertionError):
            assert_fixture({"rows": [expected["rows"][0] | change], "ok": True}, expected)
    for value in ({"rows": []}, {"ok": 1}, {"rows": None}):
        with pytest.raises(AssertionError):
            assert_fixture(expected | value, expected)
    with pytest.raises(AssertionError):
        assert_fixture(1e9 + 1e-5, 1e9)


def reconcile(c):
    response = CLIENT.post("/simulate", json={"settings": c})
    assert response.status_code == 200
    r = response.json()
    selected = [x for x in r["rows"] if x["action"] != "Hold"]
    assert len(selected) == r["attempts"] <= c["slots"]
    assert len(r["rows"]) == 36
    fee = 0
    success = days = 0.
    for x in r["rows"]:
        i = x["ref"] - 1
        minute = 40*i+15
        period = 60*c["interval"]
        wait = ((-minute) % period)/60 if period else 0
        remaining = 10+(11*i)%63-wait-c["wait"]
        assert x["remaining"] == pytest.approx(remaining)
        assert x["eligible"] == ("Both" if remaining>=24 else "Basic" if remaining>=0 else "Expired")
        risk = (31+(17*i)%67)/100
        duration = min(6,1+(7*i)%4+2*c["severe"])
        assert x["probability"] == risk and x["severity"] == duration
        k = x["action"].lower()
        if k == "hold":
            assert x["savings"] == 0
            continue
        assert remaining >= (24 if k=="premium" else 0)
        fee += c[k]
        q = 0 if c["outage"] in (k,"both") else risk*c[k+"_success"]/100
        d = q*min(duration,3 if k=="premium" else 1)
        success += q
        days += d
        assert x["savings"] == pytest.approx(5*d*c["effectiveness"]/100-c[k]
                                            -c["penalty"]*(1-q*c["effectiveness"]/100))
    n = len(selected)
    downside = fee+n*c["penalty"]
    gross = 5*days+c["penalty"]*success
    m = c["effectiveness"]/100
    assert r["spend"] == fee <= c["budget"]
    assert r["utilization"] == (pytest.approx(fee/c["budget"]) if c["budget"] else None)
    assert r["threshold"] == (pytest.approx(downside/gross) if gross else None)
    assert r["half_savings"] == pytest.approx(gross*m/2-downside)
    assert r["downside"] == downside
    assert r["days_per_attempt"] == (pytest.approx(days*m/n) if n else None)
    for point in [r,*r["curve"]]:
        mult = point.get("effectiveness",m)
        assert point["days"] == pytest.approx(days*mult)
        assert point["failed"] == pytest.approx(n-success*mult)
        assert point["savings"] == pytest.approx(5*days*mult-fee-c["penalty"]*(n-success*mult))
    return r


@pytest.mark.parametrize("preset",DEMO["presets"],ids=lambda p:p["name"])
def test_fixtures(preset):
    assert_fixture(reconcile(preset["settings"]), preset["result"])


@pytest.mark.parametrize("change",[
    dict(budget=0),dict(slots=0),dict(wait=72),dict(interval=0),
    dict(interval=1,penalty=0,effectiveness=0),dict(interval=24,basic=20,premium=20),
    dict(budget=200,slots=30,penalty=10,basic=1,premium=1,objective="service"),
    dict(basic_success=100,premium_success=100,adapt=True),
    dict(basic_success=0,premium_success=0),dict(outage="both",adapt=True),
    dict(outage="premium",adapt=True),dict(outage="basic",adapt=True),
    dict(effectiveness=1,objective="service"),dict(effectiveness=0,adapt=True)])
def test_boundaries(change):
    opts = dict(change)
    r = reconcile(DEMO["presets"][0]["settings"] | opts)
    if opts.get("adapt") and "outage" in opts:
        assert all(x["action"].lower()!=opts["outage"] for x in r["rows"])
        if opts["outage"]=="both":
            assert r["attempts"]==0
    if opts.get("wait")==72:
        assert all(x["eligible"]=="Expired" for x in r["rows"])


def test_archived_data():
    with (ROOT/"reports/robust_policy_comparison.csv").open() as source:
        lookup = {(row["policy"],float(row["truth"])):row for row in csv.DictReader(source)
                  if row["hours"]=="6" and row["policy"]!="prior" and row["truth"] in
                  ("0.0","0.25","0.5","0.75","1.0","1.25")}
    assert len(lookup)==len(DEMO["policies"])==72
    for row in DEMO["policies"]:
        original = lookup.pop((row["policy"],row["truth"]))
        for key, value in row.items():
            if key in ("policy", "truth", "hits", "selected", "fees"):
                continue  # policy and truth are exact lookup keys
            assert_fixture(value, float(original[key]), key)
        for key in ("hits", "selected", "fees"):
            assert row[key] == int(original[key])
    with (ROOT/"reports/phase13_intervals.csv").open() as source:
        ci = {x["other"]:x for x in csv.DictReader(source)
              if x["scenario"]=="nominal" and x["ref"]=="expected"}
    for row in DEMO["intervals"]:
        item = ci.pop(row["other"])
        for key in ("delta", "low", "high"):
            assert_fixture(row[key], float(item[key]), key)
    assert not ci
