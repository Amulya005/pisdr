"""Run a fitted-model integration demo. Sample bookings and offers are synthetic."""
import argparse
from datetime import date, timedelta
import random
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pisdr.artifact import save_artifact
from pisdr.config import load_config
from pisdr.features import dataco_feature_frame
from pisdr.models import build_dataco_model
from pisdr.recovery import Offer
from pisdr.recovery_scoring import recommend
from pisdr.uncertainty import conformal_threshold


def booking(i, units, days):
    return {"order_date": str(date(2017, 1, 1) + timedelta(days=i)),
            "Days for shipment (scheduled)": days, "Order Item Quantity": units,
            "Order Item Discount Rate": 0.0, "Order Item Total": units*25,
            "Product Price": 25, "Type": "DEBIT",
            "Shipping Mode": {1:"First Class", 2:"Second Class", 4:"Standard Class"}[days],
            "Customer Segment":"Consumer", "Market":"Pacific Asia",
            "Order Region":"Southeast Asia", "Category Name":"Cleats",
            "Department Name":"Apparel"}


def fixture(folder):
    cfg = load_config(overrides={"model":{"max_iter":20}})
    seed = cfg["experiment"]["seed"]
    rng = random.Random(seed)
    records, labels = [], []
    for i in range(320):
        days = rng.choice([1,2,4])
        records.append(booking(i, rng.randint(1,5), days))
        labels.append(int(rng.random() < {1:.85,2:.55,4:.22}[days]))
    model = build_dataco_model(seed=seed, max_iter=cfg["model"]["max_iter"])
    model.fit(dataco_feature_frame(records[:240]), labels[:240])
    p = model.predict_proba(dataco_feature_frame(records[240:]))[:,1]
    q = conformal_threshold(p, labels[240:], alpha=cfg["model"]["conformal_alpha"])
    save_artifact(model, q, directory=folder, model_name="synthetic-smoke-test", config=cfg)


def demo(folder):
    rows = [(Offer("A",5,8,.85,2,8), booking(321,5,1)),
            (Offer("B",4,5,.8,4,6), booking(321,4,2)),
            (Offer("C",5,5,.75,3,4), booking(321,5,4)),
            (Offer("D",5,2,.95,5,0), booking(321,5,1))]
    print("Synthetic bookings and intervention assumptions. No observed delivery outcomes.")
    for objective in ("net","days","three_plus"):
        result = recommend(rows, directory=folder, slots=2, budget=10, objective=objective)
        if objective == "net":
            print("Model:",result["model"])
            for key, p in result["predictions"].items():
                print(key,round(p["late_probability"],4),p["prediction_set"])
        d = result["decision"]
        print(objective, d["selected"], "spend", d["spend"], "expected totals",
              {k: round(v,3) for k,v in d["expected_totals"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-model", action="store_true",
                        help="Use your own trusted locally trained PISDR model")
    if parser.parse_args().local_model:
        demo(load_config()["training"]["artifact_dir"])
    else:
        with TemporaryDirectory() as folder:
            fixture(folder)
            demo(folder)
