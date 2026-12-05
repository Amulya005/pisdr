"""Inference API (FastAPI). Run: uvicorn pisdr.api:app --app-dir src

Serves the artifact produced by scripts/train_model.py (pisdr.artifact).
The request schema is the authoritative DataCo contract from
pisdr.features (DATACO_INPUT_FIELDS): the same raw order-time fields the
training pipeline consumes, with month/dow derived server-side by the
same add_time_features code - there is no second, hand-maintained schema
here. (Before the hardening pass this API defined the SYNTHETIC demo's
schema and expected a models/model.pkl that no script ever produced.)

Endpoints:
  GET  /health   - liveness + whether a valid artifact is loadable.
  GET  /model    - artifact metadata (version, features, dataset, test
                   metrics, effective config) for auditability.
  POST /predict  - late-delivery probability + conformal prediction set.

Artifact location: env PISDR_ARTIFACT_DIR, else config
training.artifact_dir, else ./models. Without a valid artifact the API
returns a structured 503 - never a fabricated prediction.

Errors are structured: {"error": {"code": ..., "detail": ...}}.
Request validation is by pydantic (types + ranges); unknown categorical
values are accepted and handled by the preprocessor's
OneHotEncoder(handle_unknown="ignore"), exactly as in training.
"""
import logging
import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .artifact import ArtifactError, load_artifact
from .features import dataco_feature_frame
from .uncertainty import classify_sets

log = logging.getLogger("pisdr.api")

app = FastAPI(title="PISDR Inference API", version="1.0.0")

_cache = {}


def artifact_dir() -> Path:
    env = os.environ.get("PISDR_ARTIFACT_DIR")
    if env:
        return Path(env)
    try:
        from .config import load_config
        return Path(load_config()["training"]["artifact_dir"])
    except Exception:
        return Path("models")


def _load():
    """Load (and cache) the artifact bundle + metadata, or raise a
    structured 503. Only existence is cached per-directory; a failed load
    is retried on the next request so training can finish while the API
    is up."""
    key = str(artifact_dir())
    if key not in _cache:
        try:
            _cache[key] = load_artifact(artifact_dir())
        except ArtifactError as exc:
            raise HTTPException(503, f"model unavailable: {exc}")
    return _cache[key]


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code,
                        content={"error": {"code": exc.status_code,
                                           "detail": exc.detail}})


class ShipmentRequest(BaseModel):
    """One shipment at order/booking time. Field names are the DataCo raw
    column names - the authoritative contract (features.DATACO_INPUT_FIELDS).
    Ranges encode data sanity (e.g. a discount rate outside [0, 1] is a
    malformed request, rejected with 422)."""
    order_date: date = Field(description="Order date, ISO format (YYYY-MM-DD)")
    scheduled_days: float = Field(alias="Days for shipment (scheduled)",
                                  ge=0, le=30)
    quantity: float = Field(alias="Order Item Quantity", gt=0)
    discount_rate: float = Field(alias="Order Item Discount Rate",
                                 ge=0, le=1)
    order_item_total: float = Field(alias="Order Item Total", ge=0)
    product_price: float = Field(alias="Product Price", ge=0)
    type: str = Field(alias="Type", min_length=1)
    shipping_mode: str = Field(alias="Shipping Mode", min_length=1)
    customer_segment: str = Field(alias="Customer Segment", min_length=1)
    market: str = Field(alias="Market", min_length=1)
    order_region: str = Field(alias="Order Region", min_length=1)
    category_name: str = Field(alias="Category Name", min_length=1)
    department_name: str = Field(alias="Department Name", min_length=1)

    model_config = {"populate_by_name": True}


class PredictionResponse(BaseModel):
    late_probability: float
    prediction_set: str  # 'confident' | 'uncertain' | 'empty' (uncertainty.classify_sets)
    uncertain: bool
    evidence: dict


@app.get("/health")
def health():
    try:
        _, metadata = _load()
        return {"status": "ok", "model_present": True,
                "model_name": metadata["model_name"],
                "schema_version": metadata["schema_version"],
                "trained_at_utc": metadata["trained_at_utc"]}
    except HTTPException:
        return {"status": "ok", "model_present": False}


@app.get("/model")
def model_info():
    _, metadata = _load()
    return metadata


@app.post("/predict", response_model=PredictionResponse)
def predict(shipment: ShipmentRequest):
    bundle, metadata = _load()
    record = shipment.model_dump(by_alias=True)
    record["order_date"] = shipment.order_date.isoformat()
    try:
        X = dataco_feature_frame(record)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    prob = float(bundle["model"].predict_proba(X)[0, 1])
    q = float(bundle["conformal_q"])
    set_type = str(classify_sets([prob], q)[0])
    return {
        "late_probability": prob,
        "prediction_set": set_type,
        "uncertain": set_type == "uncertain",
        "evidence": {
            # q = +inf is the small-calibration convention; JSON cannot
            # carry inf, so it is reported as the string "inf".
            "conformal_q": q if q != float("inf") else "inf",
            "conformal_alpha": metadata["conformal_alpha"],
            "model": bundle["model_name"],
            "schema_version": metadata["schema_version"],
        },
    }
