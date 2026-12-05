"""Streamlit decision dashboard. Run: streamlit run src/pisdr/dashboard.py
Every recommendation shown is traceable to a model output, its conformal
uncertainty flag, and the policy rule that fired - no free-text invention.

Data honesty: this dashboard displays (a) the trained model artifact's
metadata, read live from models/metadata.json when the artifact exists,
and (b) experiment REPORT files (CSVs produced by the scripts). It does
not call the API and does not fabricate live predictions; report data is
labeled by provenance (real DataCo vs synthetic demo) and simulator
outputs are always labeled simulated."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="PISDR Decision Dashboard", layout="wide")
st.title("PISDR - Supply Chain Disruption & Recovery Decisions")
st.caption("Predictions carry uncertainty intervals; recommendations show the "
           "policy rule and evidence behind them. Simulator outputs are "
           "simulated consequences under stated assumptions, not measured "
           "real-world benefits.")

# --- Model artifact status (live metadata, not a report file) -------------
artifact_dir = Path(os.environ.get("PISDR_ARTIFACT_DIR", "models"))
meta_path = artifact_dir / "metadata.json"
st.subheader("Trained model artifact")
if meta_path.exists():
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        ds = meta.get("dataset", {})
        st.write(
            f"**{meta.get('model_name')}** (schema v{meta.get('schema_version')}) "
            f"- trained {meta.get('trained_at_utc')} - conformal "
            f"q = {meta.get('conformal_q')}, alpha = {meta.get('conformal_alpha')}")
        st.write(f"Training data: {ds.get('rows', '?')} rows, "
                 f"{ds.get('period_start', '?')} to {ds.get('period_end', '?')} "
                 f"(train {ds.get('train_rows', '?')} / calibration "
                 f"{ds.get('calibration_rows', '?')} / test {ds.get('test_rows', '?')})")
        if meta.get("test_metrics"):
            st.dataframe(pd.DataFrame([meta["test_metrics"]]))
    except (OSError, json.JSONDecodeError) as exc:
        st.warning(f"Artifact metadata exists but could not be read: {exc}")
else:
    st.info("No trained model artifact found. Run scripts/train_model.py "
            "to train the model the API serves, then reload.")

# --- Experiment reports (static files, labeled by provenance) -------------
# Report discovery: real-DataCo results and synthetic-demo results are
# DIFFERENT artifacts and are never shown under the same label. The real
# experiment output is the default when it exists.
KNOWN_REPORTS = {
    "reports/dataco_policy_comparison.csv":
        "Real data - DataCo experiment (simulated consequences of real outcomes)",
    "reports/policy_comparison.csv":
        "Synthetic demo - simulated data, illustrative only",
}
available = {p: label for p, label in KNOWN_REPORTS.items() if Path(p).exists()}
if available:
    choice = st.selectbox("Policy comparison report", list(available),
                          format_func=lambda p: available[p])
    results = pd.read_csv(choice, index_col=0)
    st.subheader(available[choice])
    st.dataframe(results)
    if "total_cost" in results.columns:
        st.bar_chart(results["total_cost"])
    else:
        st.warning("This report has no total_cost column to chart.")
else:
    st.info("No policy comparison report found. Run scripts/run_demo.py "
            "(synthetic) or scripts/run_dataco_experiment.py (real DataCo) "
            "first, then reload.")
