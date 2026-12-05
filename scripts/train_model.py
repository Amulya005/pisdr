"""Train the production PISDR model and write the model artifact.

This is the missing producer half of the model lifecycle: it runs the same
leakage-safe DataCo pipeline as the experiment (three disjoint temporal
periods; preprocessor fitted on train only), calibrates the conformal
threshold on the calibration period only, evaluates once on the untouched
test period, and saves the artifact the API serves (pisdr.artifact):
models/model.joblib + models/metadata.json.

All parameters come from configs/config.yaml via pisdr.config.load_config
(seed, max_iter, conformal alpha, split fractions, artifact location) -
nothing is hardcoded here.

Run from the repo root:  python scripts/train_model.py [--config PATH]
Serve the API afterwards:  uvicorn pisdr.api:app --app-dir src
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pisdr.artifact import save_artifact
from pisdr.config import load_config
from pisdr.data import TARGET, clean_dataco, load_dataco
from pisdr.evaluate import classification_metrics, threshold_metrics
from pisdr.features import (FEATURES_DATACO, FEATURES_DATACO_CATEGORICAL,
                            FEATURES_DATACO_NUMERIC, add_time_features)
from pisdr.models import build_dataco_model
from pisdr.splits import temporal_train_cal_test
from pisdr.uncertainty import (classify_sets, conformal_threshold,
                               empirical_coverage)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None,
                    help="config YAML path (default: configs/config.yaml)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    t0 = time.time()

    def log(*a):
        print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)

    df = add_time_features(clean_dataco(load_dataco(cfg["data"]["dataco_path"])))
    log(f"clean rows: {len(df):,} | period {df['order_date'].min()} to "
        f"{df['order_date'].max()}")
    train, cal, test = temporal_train_cal_test(
        df, cal_frac=cfg["experiment"]["cal_frac"],
        test_frac=cfg["experiment"]["test_frac"])
    log(f"train {len(train):,} | calibration {len(cal):,} | test {len(test):,}")

    model = build_dataco_model(seed=cfg["experiment"]["seed"],
                               max_iter=cfg["model"]["max_iter"])
    model.fit(train[FEATURES_DATACO], train[TARGET])
    p_cal = model.predict_proba(cal[FEATURES_DATACO])[:, 1]
    p_test = model.predict_proba(test[FEATURES_DATACO])[:, 1]

    alpha = cfg["model"]["conformal_alpha"]
    q = conformal_threshold(p_cal, cal[TARGET].to_numpy(), alpha=alpha)
    metrics = classification_metrics(test[TARGET], p_test)
    metrics.update(threshold_metrics(test[TARGET], p_test,
                                     cfg["model"]["threshold"]))
    metrics["conformal_coverage"] = empirical_coverage(
        p_test, test[TARGET].to_numpy(), q)
    metrics["conformal_q"] = q
    set_types = classify_sets(p_test, q)
    metrics["pct_uncertain"] = float((set_types == "uncertain").mean())
    metrics["pct_empty"] = float((set_types == "empty").mean())
    log("test metrics:", {k: (round(v, 4) if isinstance(v, float) else v)
                          for k, v in metrics.items()})

    artifact_dir = Path(cfg["training"]["artifact_dir"])
    metadata = save_artifact(
        model, q, directory=artifact_dir,
        model_name=cfg["model"]["name"], config=cfg,
        feature_info={"numeric": FEATURES_DATACO_NUMERIC,
                      "categorical": FEATURES_DATACO_CATEGORICAL},
        dataset_info={
            "source": cfg["data"]["dataco_path"],
            "rows": int(len(df)),
            "period_start": str(df["order_date"].min()),
            "period_end": str(df["order_date"].max()),
            "train_rows": int(len(train)),
            "calibration_rows": int(len(cal)),
            "test_rows": int(len(test)),
            "test_base_rate": float(test[TARGET].mean()),
        },
        metrics=metrics)
    log(f"artifact written: {artifact_dir}/"
        f"{cfg['training']['model_filename']} + "
        f"{cfg['training']['metadata_filename']} "
        f"(schema v{metadata['schema_version']}, q={q:.4f})")


if __name__ == "__main__":
    main()
