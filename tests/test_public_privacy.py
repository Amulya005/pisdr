import importlib.util
from pathlib import Path
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def script(name):
    spec = importlib.util.spec_from_file_location(name,ROOT/"scripts"/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pooled_output_has_no_keys_or_individual_scores():
    module = script("run_dependence_analysis")
    df = pd.DataFrame({"n_orders":[1,3]*15, "late":[0,1]*15, "order_date":"private",
                       "Order Region":"private", "Category Name":"private"})
    for field in ("p_late","p_max","p_copula_0.0","p_copula_0.3","p_copula_0.6","p_copula_0.9"):
        df[field] = .5
    result = module.lot_summary(df)
    assert result.shape == (1,10)
    assert not set(result) & set(df)
    assert result.iloc[0].tolist() == [30,60,15]+[.5]*7
    with pytest.raises(ValueError):
        module.lot_summary(df.iloc[:1])
    actual = pd.read_csv(ROOT/"reports/dependence_summary.csv")
    assert actual.shape == (1,10) and list(actual)==list(result)
    assert actual.iloc[0,:3].tolist()==[8336,45133,2332]


def test_private_outputs_excluded(monkeypatch):
    guard = script("publication_guard")
    paths = guard.check_candidate()
    assert not paths & guard.RETIRED
    assert len([p for p in paths if p.startswith("reports/") and p.endswith(".csv")])==25
    for unsafe in guard.RETIRED | {"reports/orders.csv","models/model.joblib",".env.local"}:
        monkeypatch.setattr(guard,"inventory",lambda: paths | {unsafe})
        with pytest.raises(ValueError):
            guard.check_candidate()


def test_asset_tampering_fails(monkeypatch):
    guard = script("publication_guard")
    checks = guard.reviewed()
    checks["frontend/public/demo.json"] = "0"*64
    monkeypatch.setattr(guard,"reviewed",lambda: checks)
    with pytest.raises(ValueError,match="changed asset"):
        guard.check_candidate()
