"""End-to-end artifact + API integration tests.

Trains a REAL (small) DataCo-schema model, saves it through
pisdr.artifact, and serves it through the FastAPI app - the exact
training -> artifact -> API path the acceptance criteria require.
Also covers artifact validation failures and the no-artifact 503.
"""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from pisdr import api  # noqa: E402
from pisdr.artifact import ArtifactError, load_artifact, save_artifact  # noqa: E402
from pisdr.config import load_config  # noqa: E402
from pisdr.data import TARGET  # noqa: E402
from pisdr.features import add_time_features  # noqa: E402
from pisdr.models import build_dataco_model  # noqa: E402
from pisdr.uncertainty import conformal_threshold  # noqa: E402

RECORD = {
    "order_date": "2017-06-15",
    "Days for shipment (scheduled)": 4,
    "Order Item Quantity": 2,
    "Order Item Discount Rate": 0.1,
    "Order Item Total": 120.5,
    "Product Price": 60.25,
    "Type": "DEBIT",
    "Shipping Mode": "Standard Class",
    "Customer Segment": "Consumer",
    "Market": "Europe",
    "Order Region": "Northern Europe",
    "Category Name": "Sporting Goods",
    "Department Name": "Fitness",
}


def _tiny_training_frame(n=240, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        r = dict(RECORD)
        r["order_date"] = pd.Timestamp("2016-01-01") + pd.Timedelta(days=int(i))
        r["Days for shipment (scheduled)"] = int(rng.integers(1, 5))
        r["Order Item Quantity"] = int(rng.integers(1, 6))
        rows.append(r)
    df = pd.DataFrame(rows)
    df[TARGET] = (rng.random(n) < 0.4).astype(int)
    return add_time_features(df)


@pytest.fixture()
def artifact_dir(tmp_path):
    from pisdr.features import FEATURES_DATACO
    df = _tiny_training_frame()
    model = build_dataco_model(seed=42, max_iter=10)
    model.fit(df[FEATURES_DATACO], df[TARGET])
    p = model.predict_proba(df[FEATURES_DATACO])[:, 1]
    q = conformal_threshold(p, df[TARGET].to_numpy(), alpha=0.10)
    cfg = load_config()
    save_artifact(model, q, directory=tmp_path, model_name="test-model",
                  config=cfg, dataset_info={"rows": len(df)},
                  metrics={"pr_auc": 0.5})
    return tmp_path


@pytest.fixture()
def client(artifact_dir, monkeypatch):
    monkeypatch.setenv("PISDR_ARTIFACT_DIR", str(artifact_dir))
    api._cache.clear()
    yield TestClient(api.app)
    api._cache.clear()


def test_artifact_round_trip(artifact_dir):
    bundle, metadata = load_artifact(artifact_dir)
    assert metadata["model_name"] == "test-model"
    assert bundle["model_name"] == "test-model"
    assert metadata["config"]["model"]["conformal_alpha"] == 0.10


def test_artifact_missing_and_corrupt(tmp_path):
    with pytest.raises(ArtifactError):
        load_artifact(tmp_path)
    (tmp_path / "metadata.json").write_text('{"format": "pisdr-artifact/1",'
                                            ' "schema_version": 1,'
                                            ' "model_filename": "model.joblib"}')
    (tmp_path / "model.joblib").write_bytes(b"not a model")
    with pytest.raises(ArtifactError):
        load_artifact(tmp_path)


def test_health_and_model_endpoints(client):
    h = client.get("/health")
    assert h.status_code == 200 and h.json()["model_present"] is True
    m = client.get("/model")
    assert m.status_code == 200
    assert m.json()["model_name"] == "test-model"
    assert "features" in m.json() and "test_metrics" in m.json()


def test_predict_valid_record(client):
    r = client.post("/predict", json=RECORD)
    assert r.status_code == 200, r.text
    body = r.json()
    assert 0.0 <= body["late_probability"] <= 1.0
    assert body["prediction_set"] in ("confident", "uncertain", "empty")
    assert body["uncertain"] == (body["prediction_set"] == "uncertain")
    assert body["evidence"]["model"] == "test-model"


def test_predict_unknown_category_accepted(client):
    rec = dict(RECORD)
    rec["Category Name"] = "A Category Never Seen In Training"
    r = client.post("/predict", json=rec)
    assert r.status_code == 200  # handle_unknown="ignore", as in training


def test_predict_invalid_inputs_rejected(client):
    bad = dict(RECORD)
    bad["Order Item Discount Rate"] = 2.5  # outside [0, 1]
    assert client.post("/predict", json=bad).status_code == 422
    bad2 = dict(RECORD)
    del bad2["Market"]
    assert client.post("/predict", json=bad2).status_code == 422
    bad3 = dict(RECORD)
    bad3["order_date"] = "15/06/2017"  # not ISO
    assert client.post("/predict", json=bad3).status_code == 422


def test_no_artifact_gives_structured_503(tmp_path, monkeypatch):
    monkeypatch.setenv("PISDR_ARTIFACT_DIR", str(tmp_path / "empty"))
    api._cache.clear()
    c = TestClient(api.app, raise_server_exceptions=False)
    r = c.post("/predict", json=RECORD)
    assert r.status_code == 503
    assert r.json()["error"]["code"] == 503
    h = c.get("/health")
    assert h.json()["model_present"] is False
    api._cache.clear()
