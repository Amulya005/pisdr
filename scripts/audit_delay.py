"""Local-only aggregate report for the existing DataCo model."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import numpy as np
from pisdr.artifact import load_artifact
from pisdr.config import load_config
from pisdr.data import clean_dataco, load_dataco, TARGET
from pisdr.features import add_time_features, FEATURES_DATACO
from pisdr.splits import temporal_train_cal_test
from pisdr.delay_audit import KEY, PLAN, orders, compare


def main():
    cfg = load_config()
    bundle, meta = load_artifact(cfg["training"]["artifact_dir"],expected_schema_version=1)
    exp = meta["config"]["experiment"]
    frame = add_time_features(clean_dataco(load_dataco(cfg["data"]["dataco_path"])))
    train, cal, test = temporal_train_cal_test(frame,cal_frac=exp["cal_frac"],test_frac=exp["test_frac"])
    for name, part in [("train_rows",train),("calibration_rows",cal),("test_rows",test)]:
        if len(part) != meta["dataset"][name]:
            raise ValueError("Split sizes differ from training metadata")
    if set(cal[KEY]) & (set(train[KEY]) | set(test[KEY])):
        raise ValueError("Order spans calibration and another split")
    p = bundle["model"].predict_proba(test[FEATURES_DATACO])[:,1]
    brier = np.mean((p-test[TARGET].to_numpy())**2)
    if not np.isclose(brier,meta["test_metrics"]["brier"],atol=1e-6):
        raise ValueError("Model and test data do not reproduce recorded Brier score")
    early = orders(train,np.zeros(len(train)))
    recent = orders(test,p)
    print("Historical excess shipping days only. No observed intervention effects.")
    print("Test lines",len(test),"orders",len(recent),"cancelled",int(recent.cancelled.sum()),
          "Brier",round(float(brier),5))
    print("Noncancelled orders with >=3 excess days",int((recent.excess>=3).sum()))
    print("Of those, scheduled for >=3 days at booking",int(((recent.excess>=3)&(recent[PLAN]>=3)).sum()))
    print("Daily top 10%, rounded up. Cancelled orders consume slots and receive zero credit.")
    print("mean = observed excess days per selected order. oracle uses hindsight.")
    for method, row in compare(early,recent).items():
        print(method,row)


if __name__ == "__main__":
    main()
