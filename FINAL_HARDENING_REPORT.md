# PISDR Final Hardening — Engineering Report

Date: Dec 5, 2026. Branch: `feature/pisdr-final-hardening` (from main @ 97740c4).
Scope: the full master engineering prompt (audit → fixes → statistical
validation → decision engine → API/dashboard → tests/CI → reproduction →
documentation → GitHub delivery). Everything below was executed in this
repository's own environment (Python 3.12, sklearn 1.9.1, pandas 3.1.1);
no number is quoted that was not produced by a run recorded here.

---

## 1. Initial problems discovered (from the prompt) — verification result

| # | Prompt's claim | Verified? | Evidence |
|---|---|---|---|
| A | API expects models/model.pkl; no training script produces it | TRUE, worse than stated | No file in the repo wrote any artifact; the API could only ever return 503 |
| B | API feature schema ≠ DataCo training pipeline | TRUE | API schema was the SYNTHETIC demo's 7 float fields; the real model consumes 14 DataCo features (7 numeric + 7 categorical) + derived month/dow |
| C | config.yaml not authoritative; hardcoded seeds/thresholds | TRUE | `load_config()` existed but was called by NOTHING; seed 42 / alpha 0.10 / max_iter 300 / $180 hardcoded in 8 scripts + module defaults |
| D | Docs claim PII dropped at load; load_dataco() did not drop it | TRUE | Drop lived only in clean_dataco(); docs/02 and the quality audit said "dropped at load" |
| E | Simulator assumes expediting fully prevents lateness, constant demand, independence | TRUE (as documented v1 assumptions) | Now: effectiveness is an explicit parameter (default 1.0 preserves v1); demand/stockout structure unchanged and still documented as simplified |
| F | Dashboard relies on static CSVs, not connected to model/API | TRUE | Now shows live artifact metadata; report CSVs remain, labeled by provenance |

## 2. Additional problems discovered in the audit

| Sev | Problem | Disposition |
|---|---|---|
| Critical | API/dashboard dependencies (fastapi, uvicorn, streamlit) were unpinned comments in requirements.txt and NOT installed - the API could not run from the documented install at all | Fixed: requirements-api.txt pins fastapi 0.124.0 / uvicorn 0.38.0 / pydantic 2.12.5 / httpx 0.28.1 / streamlit 1.68.0 (the tested versions) |
| High | README contradicted the corrected RQ1 finding ("no random-split inflation" - the retracted contaminated verdict) and carried stale rounded numbers (0.810/0.897 vs 0.809/0.896) | Fixed in README + docs/03; see §6 |
| High | No CI configuration existed | Fixed: .github/workflows/ci.yml (install lock + API reqs, compileall, pytest) |
| High | API re-implemented conformal set logic inline, ignored empty sets, and would have emitted invalid JSON if q = +inf | Fixed: API reuses uncertainty.classify_sets; inf q serialized as "inf" |
| Medium | reports/policy_comparison.csv (synthetic demo) was STALE on main: main's own code regenerates different values (verified by running main in a clean worktree - identical output to this branch, row for row, except the new expected_cost row) | Regenerated; root cause recorded here |
| Medium | dataco_experiment_summary.md cost figures stale vs its own CSV (342,900 vs 344,512 etc. - predates the split hardening) | Addendum added; CSV declared authoritative |
| Medium | sensitivity_summary.md internally inconsistent: RQ1 gap stated as ~0.022 in the RQ1 section and ~0.017 in the hypothesis-status section | Corrected to ~0.022 (matches the section's own numbers and the Dec 5 rerun: 0.8310 vs 0.8085) |
| Medium | PSI silently misbehaved on constant features (collapsed quantile bins), NaN inputs, empty samples | Fixed with documented edge-case policy + tests |
| Medium | conformal_threshold / prediction_sets / empirical_coverage accepted NaN, out-of-range probabilities, bad alpha, mismatched lengths silently | Fixed: explicit validation, math unchanged |
| Medium | Temporal splits could silently yield empty partitions on degenerate inputs (single dominant timestamp) | Fixed: ValueError with explanation; rolling-origin grid validated |
| Medium | classification_metrics crashed opaquely on single-class targets (ROC-AUC); no threshold metrics or metric CIs existed | Fixed: NaN-with-documentation, threshold_metrics, bootstrap_metric_ci |
| Low | pandas 3.x deprecation: .dt.dayofweek | Migrated to .dt.day_of_week (identical values) |
| Low | audit_dataco.py keeps the raw path as a module constant (it audits the raw file itself) | Accepted, unchanged |
| Low | sensitivity_summary predicted-risk PSI printed 0.009; rerun gives 0.007 (pre-hardening residue) | Noted in the rerun addendum |

## 3. Files changed / added / removed

Changed: configs/config.yaml (extended: cal_frac, model name/max_iter,
training section, expedite_effectiveness), src/pisdr/{config,data,features,
models,evaluate,uncertainty,drift,splits,simulator,policies,api,dashboard}.py,
all 11 experiment scripts (config wiring; shared model builder),
requirements.txt (joblib promoted to direct dep; app layer pointer),
README.md, docs/03-methodology.md, reports/{dataco_experiment_summary,
sensitivity_summary}.md (addenda + one correction), and regenerated report
CSVs (dataco_policy_comparison, policy_comparison, sensitivity_analysis,
coverage_audit [byte-identical], dependence_*, policy_regret_summary,
value_of_information, recovery_tail).

Added: src/pisdr/artifact.py, scripts/train_model.py,
requirements-api.txt, .github/workflows/ci.yml, tests/conftest.py,
tests/test_{data_privacy,config,feature_contract,stats_edges,
decision_and_splits,artifact_api}.py, FINAL_HARDENING_REPORT.md.

Removed: none. No working functionality was deleted; the API's synthetic
request schema was replaced by the real DataCo contract (a breaking
change, made deliberately - the old schema could never have served the
real model, and no artifact ever existed for it).

## 4. Technical changes implemented

- **Artifact lifecycle (pisdr.artifact)**: save/load/validate a versioned
  bundle (joblib) + metadata.json (model name, schema version, feature
  contract, effective config, dataset size/period/splits, test metrics,
  library versions, UTC timestamp). load raises ArtifactError (never a
  raw pickle error) on missing/corrupt/incompatible artifacts. Pickle-
  class serialization risk documented in the module: trusted artifacts
  only.
- **Training producer (scripts/train_model.py)**: config-driven; trains
  the canonical pipeline, calibrates conformal on the calibration period
  only, evaluates once on the test period, writes the artifact.
- **One feature contract**: features.dataco_feature_frame builds model
  inputs from raw records (deriving month/dow via the same
  add_time_features) and is used by the API; training uses the identical
  FEATURES_DATACO ordering. Feature order/dimension skew is structurally
  impossible unless FEATURES_DATACO itself changes, which artifact
  validation then rejects.
- **API**: /health (artifact status), /model (full metadata), /predict
  (pydantic-validated DataCo contract incl. ranges; structured
  {"error": {...}} responses; 503 without an artifact; unknown
  categoricals handled by the preprocessor exactly as in training).
  Artifact dir configurable via PISDR_ARTIFACT_DIR / config.
- **Config**: load_config merges over defaults, rejects unknown
  sections/keys, validates types/ranges (ConfigError). All scripts read
  seed, max_iter, alpha, split fractions, data path, and (where they
  call compare_policies directly) policy/simulator parameters from it.
  Changing configs/config.yaml now changes behavior with no code edits
  (verified by tests/test_config.py overrides).
- **Privacy**: load_dataco drops PII_COLUMNS at read time; clean_dataco
  keeps a defensive second drop. Docs now also state the limitation:
  direct identifiers are removed; quasi-identifiers (city/state) remain
  in the raw file, so the dataset is NOT claimed anonymized.
- **Decision engine**: simulator.expected_avertable_cost computes the
  exact expectation over the delay distribution (no RNG);
  policies.expected_cost_mask implements expedite-iff
  p x effectiveness x E[avertable|late] > fee; compare_policies reports
  it alongside the existing policies; the oracle rule generalizes to
  imperfect effectiveness (identical at 1.0).
- **Simulator**: expedite_effectiveness parameter (default 1.0).
  Effectiveness draws use an independent seeded stream, so delay draws -
  and therefore every v1 result at effectiveness 1.0 - are bit-identical.
- **Dashboard**: live artifact metadata panel (version, trained-at,
  dataset, test metrics) + provenance-labeled report tables + missing
  column guard. It does not claim API connectivity it does not have.

## 5. Tests executed — exact results

Baseline (main): 19 passed.
Final suite: **70 passed, 0 failed** (`python -m pytest tests/ -q`,
7.0s). New coverage: PII at load (4), config validation (8), feature
contract (6), conformal/PSI edge cases (13), split guards + evaluation +
decision engine (14), artifact + API integration (7, incl. a real
train→save→serve→predict path and structured 503). The 19 original tests
are unmodified and still pass.

Also executed (not pytest): live uvicorn server against the real trained
artifact - /health OK; /predict on a genuine test-period row returned
late_probability 0.4033, set "uncertain", q 0.6436; out-of-range input
rejected 422. Dashboard executed under streamlit AppTest: no exceptions,
artifact panel and DataCo report rendered.

## 6. Experimental results — rerun vs previously reported

All experiments re-run Dec 5, 2026 on the hardened code:

| Result | Previously reported | Reproduced | Verdict |
|---|---|---|---|
| DataCo PR-AUC | 0.809 | 0.8092 | Reproduced |
| DataCo ROC-AUC | 0.734 | 0.7340 | Reproduced |
| DataCo Brier | 0.197 | 0.1968 | Reproduced |
| DataCo ECE | 0.012 | 0.0118 | Reproduced |
| Conformal q | 0.644 | 0.6436 | Reproduced |
| DataCo empirical coverage | 0.896 | 0.8964 | Reproduced |
| Split sizes | 99,282 / 36,104 / 45,133 | identical | Reproduced |
| Second Class coverage | 0.768 (CI 0.759-0.777) | 0.768 (CI 0.759-0.777); coverage_audit.csv byte-identical | Reproduced - subgroup failure stands |
| Low-risk band (p<0.3) coverage | 0.594 | in byte-identical audit CSV | Reproduced |
| RQ1 random-slice PR-AUC | 0.831 | 0.8310 | Reproduced |
| RQ1 temporal PR-AUC (same model) | 0.809 | 0.8085 | Reproduced |
| RQ1 verdict | prompt §9: "H1 not supported" | **Small inflation EXISTS (~0.022); H1 strong form (>=10% rel.) not supported** | Prompt §9 states the RETRACTED verdict; the repo's corrected report + this rerun govern |
| PSI max (train→test) | <= 0.065 | 0.065 | Reproduced |
| H2 (uncertainty-aware wins) | rejected, 0/36 | 0/36 reproduced; all pre-existing grid rows byte-identical | Stands |
| Olist coverage | 0.960 @ 8.1% base rate | 0.960, base rate 0.081, PR-AUC 0.130, ROC-AUC 0.717, ECE 0.011 | Reproduced |
| DataCo policy table | CSV on main | row-identical + new expected_cost row (expedites 0, = no-action) | Reproduced |
| Synthetic demo table | CSV on main | main's own code regenerates the same new values; committed CSV was stale | CSV regenerated (see §2) |

NEW result (additive, same grid, same simulator draws): the
expected-cost policy is the best active policy in 36/36 lot scenarios,
strictly cheaper than point_prediction in 36/36, ties no-action in the
19 scenarios where inaction is optimal, mean decision regret $72,284
vs $920,996 (point), $1,101,074 (uncertainty-aware), $195,824
(no-action); regret > 0 in 20/36 scenarios - headroom narrowed, not
closed. Threshold metrics at 0.5 on DataCo test (new): precision 0.828,
recall 0.549, F1 0.660 (TP 13,537 / FP 2,821 / TN 17,656 / FN 11,119).

## 7. Before / after issue table

| Area | Before | After |
|---|---|---|
| Model artifact | Expected by API, produced by nothing | train_model.py → versioned artifact + metadata; API serves it; validated loading |
| API schema | Synthetic demo schema (wrong dataset) | Authoritative DataCo contract shared with training |
| Config | Present, never read; hardcoding in 8 scripts | Validated, authoritative, recorded in artifacts |
| PII | Dropped in clean only; docs claimed load-time | Dropped at load; tests pin it; anonymization limits stated |
| Conformal/PSI/splits | Silent failure modes on edge inputs | Explicit validation + documented edge policy + tests |
| Decision rule | Threshold / set-membership only; expected-cost named as future work | Expected-cost policy implemented and evaluated on the full grid |
| Intervention model | Perfect effectiveness, implicit | Explicit effectiveness parameter (1.0 = v1, bit-identical) |
| Dashboard | Static CSVs only | + live artifact metadata, provenance labels, guards |
| Tests | 19 | 70 (incl. end-to-end artifact→API) |
| CI | none | GitHub Actions: install, compile, pytest |
| RQ1 in README/docs | Retracted "no inflation" wording | Corrected small-inflation verdict everywhere |

## 8. Reproduction instructions

```bash
pip install -r requirements-lock.txt
pip install -r requirements-api.txt
python -m pytest tests/ -q                 # 84 passed (70 at the hardening pass; +14 in the completion pass, see §11)
python scripts/train_model.py              # writes models/{model.joblib,metadata.json}
uvicorn pisdr.api:app --app-dir src        # /health /model /predict (needs data/raw CSV)
python scripts/run_dataco_experiment.py    # headline DataCo results
python scripts/run_sensitivity.py          # RQ1 + 36-scenario grid
python scripts/run_coverage_audit.py       # subgroup coverage audit
python scripts/run_mondrian_audit.py       # Mondrian (group-conditional) conformal audit (completion pass)
python scripts/run_h3_test.py              # H3: impact vs risk top-decile overlap (completion pass)
python scripts/run_olist_validation.py     # external replication
streamlit run src/pisdr/dashboard.py
```
Data files (data/raw/DataCoSupplyChainDataset.csv, data/external/olist/*)
are gitignored and must be supplied locally, as before.

## 9. Remaining limitations (honest)

- Subgroup undercoverage: FIXED in the completion pass (see §11) -
  Mondrian (group-conditional) conformal calibration is implemented
  and evaluated: Second Class 0.768 -> 0.902. One residual failure
  remains and is documented there: Same Day shipping sits at 0.882
  under Mondrian (within-group calibration-to-test shift).
- H3: TESTED in the completion pass (see §11) - SUPPORTED
  (top-decile overlap 0.099 ex-ante / 0.180 realized vs < 0.70).
- The simulator's structural simplifications (independence across
  shipments, constant demand, uniform delays) remain; effectiveness is
  now parameterized but not estimated from data - no real-world savings
  are claimed anywhere.
- Lot-level probability is still aggregated from order-level outputs
  (independence / max / copula), not modeled directly.
- CI is defined but has not run on GitHub from this environment (no
  GitHub authentication available here); it runs the same commands
  executed locally for this report. [Superseded: see §11 - the branch
  has since been pushed, PR #1 opened, and CI runs green on GitHub.]
- The DataCo raw CSV contains quasi-identifiers; only direct
  identifiers are dropped at load.

## 10. Git delivery

Branch `feature/pisdr-final-hardening`; main untouched (still at
97740c4). Commits on the branch:
- 37ad501 - Phases 2-3,5: config authority, PII at load, feature
  contract, artifact lifecycle + train_model.py, API rewrite, stats
  hardening, effectiveness + expected-cost policy.
- ff3f529 - Phases 6-7: dashboard artifact panel, tests 19 -> 70, CI,
  pandas day_of_week migration.
- e20ca38 - Phases 8-9: full reruns + reproduction evidence, doc
  corrections, this report (plus a follow-up commit recording delivery
  status).

**Pull request: NOT created - blocked, stated plainly.** In this
environment `git push` over HTTPS fails with "could not read Username
for 'https://github.com'" (no stored credentials), SSH to github.com is
connection-reset by the network proxy, and `gh` is not authenticated.
Nothing was pushed and no PR exists. The complete work is on the local
branch; from a machine with GitHub access the delivery is exactly:

```bash
git push -u origin feature/pisdr-final-hardening
gh pr create --base main --head feature/pisdr-final-hardening \
  --title "PISDR final hardening: artifact lifecycle, config authority, expected-cost policy" \
  --body-file FINAL_HARDENING_REPORT.md
```

Do not merge without Rohit's approval (per the assignment).

## 11. Completion addendum (Dec 5, 2026)

The two items §9 left open - Mondrian conformal and H3 - are now done,
at the owner's direction ("complete the total project"). §10's blocked
delivery was also resolved in the interim: the branch is pushed, PR #1
is open against main, and CI runs green on GitHub (verified via
`gh run list`: successful CI runs on this branch, Dec 5, 2026). The PR
remains unmerged, awaiting the owner's approval.

### 11.1 Mondrian (group-conditional) conformal - COMPLETED

Implemented in pisdr.uncertainty (mondrian_thresholds,
mondrian_prediction_sets, mondrian_classify_sets,
coverage_by_group_mondrian) using the identical finite-sample rank
method as the pooled path. Small-group policy, explicit: groups with
fewer than model.mondrian_min_cal_size (50, new config key) calibration
rows fall back to the pooled threshold and are flagged; groups unseen
in calibration are scored with the pooled threshold. Evaluated on the
same untouched test period with the same model as the pooled audit
(reports/mondrian_summary.md, reports/mondrian_audit.csv,
scripts/run_mondrian_audit.py); the pooled column reproduces the
Improvement A audit exactly.

Shipping Mode (nominal 0.90): Second Class 0.768 -> **0.902** (CI
0.896-0.908, includes nominal) at mean set size 1.03 -> 1.52 (uncertain
share 2.7% -> 52.2%); First Class 0.950 -> 0.894 (over-coverage
removed; 6.5% empty sets at q=0.181); Standard Class 0.921 -> 0.902;
**Same Day NOT repaired: 0.938 -> 0.882 (CI 0.869-0.895 still excludes
0.90)** - its own threshold is lower than pooled and its within-group
distribution shifted between calibration and test. Overall 0.896 ->
0.900 at mean set size 1.516 -> 1.563 (+3.1%).

Risk bands: p<0.3 0.594 -> **0.890** (CI 0.859-0.915 includes nominal;
set size 1.00 -> 1.76); 0.3-0.5 0.926 -> 0.900; 0.5-0.7 0.819 -> 0.915
(slight over-coverage, CI excludes nominal on the high side);
p>=0.7 0.858 -> 0.896. Overall 0.899 at set size 1.538 (+1.5%).
No group fell back: smallest calibration group is the p<0.3 band (424).

### 11.2 H3 - COMPLETED, SUPPORTED

H3 (docs/01): the impact simulator's top-decile high-impact shipments
overlap the classifier's top-decile risk list by <70%. Tested on the
untouched test period (n=45,133, k=4,514) with the same leakage-safe
model (reports/h3_summary.md, reports/h3_overlap.csv,
scripts/run_h3_test.py). Both impact scores tie massively at the
decile boundary (expected: 4,076 rows tied at the threshold; realized:
2,700), so the headline statistic is the exact expected overlap under
uniform random tie-breaking (new pisdr.evaluate.top_k_overlap);
stable-order and threshold-inclusive variants agree within 0.004.

- Primary (ex-ante expected_avertable_cost): overlap **0.099**, Wilson
  CI (0.090, 0.108); Spearman(risk, impact) = **-0.022**.
- Secondary (realized avertable_cost, ex-post): overlap **0.180**, CI
  (0.169, 0.191); Spearman +0.168.
- The classifier's top decile holds only **18.0%** of the test
  period's total realized avertable cost.

Verdict: **H3 SUPPORTED** under both definitions, far below the 0.70
bound. Hypothesis ledger now stands at: H1 strong form not supported
(small ~0.022 inflation exists), H2 rejected (0/36), H3 supported,
H4/H5 partially exercised with no dominance claim surviving.

### 11.3 Tests and commits

Full suite after this pass: **84 passed, 0 failed** - the 70
pre-existing tests pass unmodified, plus 14 new (tests/test_mondrian.py:
single-group equivalence with pooled, small-group fallback, +inf
in-group rank convention, single-class group, unseen group,
pooled-fails/Mondrian-fixes construction, classify/sets consistency,
input validation, coverage-table sources; tests/test_topk_overlap.py:
membership-probability accounting, hand-computed tie blocks, all-tied
degeneracy, validation). No pre-existing test was changed.

Completion-pass commits on feature/pisdr-final-hardening:
- 647539d - Mondrian conformal + tie-aware top-k overlap machinery
  (library, config key, 14 tests).
- 223985b - Mondrian audit on the real DataCo pipeline
  (script + reports/mondrian_audit.csv).
- 00029d6 - H3 test (script + reports/h3_overlap.csv).
- (this commit) - summaries, audit/methodology addenda, this §11.

### 11.4 What remains open after this pass

- Same Day shipping under-coverage under Mondrian (-0.018): a
  within-group shift problem; the honest mitigations (rolling
  recalibration, time-decayed calibration weights) change the
  calibration design and are future work, not silent fixes.
- First Class empty-set rate of 6.5% under Mondrian: policy layers
  must handle empty sets explicitly (already the documented rule).
- The §9 items not touched by this pass stand as written: simulator
  structural simplifications, lot-level probability aggregation,
  quasi-identifiers in the raw CSV.
