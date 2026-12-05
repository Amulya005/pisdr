"""Model artifact lifecycle: save / load / validate the trained model.

Before the final-hardening pass there was NO artifact producer: the API
expected `models/model.pkl` and no script ever wrote it, so the API could
only return 503. This module is now the single artifact implementation,
used by scripts/train_model.py (producer) and pisdr.api (consumer).

Artifact layout (directory from config `training.artifact_dir`):
  model.joblib   - joblib dump of a dict: the fitted sklearn Pipeline, the
                   conformal threshold, and the feature contract.
  metadata.json  - human-readable provenance: model name, schema version,
                   feature lists, effective config, dataset size/period,
                   split sizes, test metrics, library versions, timestamp.

SECURITY: joblib/pickle deserialization executes code. Only ever load
artifacts produced by this project's own training pipeline on a trusted
machine; never load an artifact file received from an untrusted source.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib

from .features import FEATURES_DATACO, DATACO_INPUT_FIELDS

ARTIFACT_FORMAT = "pisdr-artifact/1"


class ArtifactError(RuntimeError):
    """Raised when a model artifact is missing, corrupted or incompatible."""


def save_artifact(model, conformal_q, *, directory, model_name, config,
                  feature_info=None, dataset_info=None, metrics=None):
    """Write model.joblib + metadata.json into `directory`. Returns the
    metadata dict. `config` is the effective (validated) config; it is
    recorded verbatim so every artifact traces to its exact settings."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    schema_version = int(config["training"]["schema_version"])
    bundle = {
        "format": ARTIFACT_FORMAT,
        "schema_version": schema_version,
        "model": model,
        "conformal_q": float(conformal_q),
        "model_name": model_name,
        "features": list(FEATURES_DATACO),
        "input_fields": list(DATACO_INPUT_FIELDS),
    }
    model_path = directory / config["training"]["model_filename"]
    joblib.dump(bundle, model_path)

    import numpy, pandas, sklearn
    metadata = {
        "format": ARTIFACT_FORMAT,
        "schema_version": schema_version,
        "model_name": model_name,
        "model_filename": config["training"]["model_filename"],
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "conformal_q": float(conformal_q),
        "conformal_alpha": config["model"]["conformal_alpha"],
        "features": list(FEATURES_DATACO),
        "input_fields": list(DATACO_INPUT_FIELDS),
        "feature_info": feature_info or {},
        "dataset": dataset_info or {},
        "test_metrics": metrics or {},
        "config": config,
        "versions": {"sklearn": sklearn.__version__,
                     "numpy": numpy.__version__,
                     "pandas": pandas.__version__},
    }
    meta_path = directory / config["training"]["metadata_filename"]
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2, default=str)
    return metadata


def load_artifact(directory, expected_schema_version=None):
    """Load and validate an artifact directory. Returns (bundle, metadata).
    Raises ArtifactError - never a raw pickle/KeyError - when the artifact
    is missing, unreadable, or schema-incompatible, so the API can map it
    to a clean 503."""
    directory = Path(directory)
    meta_path = directory / "metadata.json"
    if not meta_path.exists():
        raise ArtifactError(f"no model artifact metadata at {meta_path} - "
                            "run scripts/train_model.py first")
    try:
        with open(meta_path, "r", encoding="utf-8") as fh:
            metadata = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactError(f"artifact metadata unreadable: {exc}") from exc
    if metadata.get("format") != ARTIFACT_FORMAT:
        raise ArtifactError(f"unrecognized artifact format: "
                            f"{metadata.get('format')!r}")
    if (expected_schema_version is not None
            and metadata.get("schema_version") != expected_schema_version):
        raise ArtifactError(
            f"artifact schema_version {metadata.get('schema_version')} != "
            f"expected {expected_schema_version}")
    model_path = directory / metadata.get("model_filename", "model.joblib")
    if not model_path.exists():
        raise ArtifactError(f"model file missing: {model_path}")
    try:
        bundle = joblib.load(model_path)
    except Exception as exc:  # corrupted or foreign file
        raise ArtifactError(f"model file could not be loaded: {exc}") from exc
    if not isinstance(bundle, dict) or "model" not in bundle \
            or "conformal_q" not in bundle:
        raise ArtifactError("model file is not a PISDR artifact bundle")
    if list(bundle.get("features", [])) != list(FEATURES_DATACO):
        raise ArtifactError("artifact feature list does not match the "
                            "current FEATURES_DATACO contract")
    return bundle, metadata
