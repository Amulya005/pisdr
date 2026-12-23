# PISDR — Supply Chain Recovery Decision Intelligence

**Predict delays. Prioritize interventions. Understand when recovery is worth the cost.**

[**Open the live demo**](https://amulya005.github.io/pisdr/) · Choose **Guided demo** to explore eight synthetic scenarios. Try the premium carrier outage, then compare the cost of acting with the cost of waiting. Live inference and CSV uploads require the local app.

A dispatch team has six intervention slots and a limited budget. Should it spend one now on an almost certain one-day delay, or save it for a shipment that could arrive three days late? PISDR estimates delay risk, ranks exposure and compares the cost of acting with the cost of waiting.

![Executive dashboard showing a synthetic recovery plan and its break-even point](docs/audit/desktop/overview.png)

[Simulator preview](docs/screenshots/corrected-simulator.png) · [Mobile view](docs/audit/mobile/overview.png) · [Guided demo](docs/demo_walkthrough.md) · [Portfolio assessment](reports/final_portfolio_assessment.md) · [Technical case study](docs/technical_case_study.md) · [Interview guide](docs/interview_preparation.md)

## Should dispatch wait for a better opportunity?

The normal synthetic plan has two slots left at noon but only one budget unit. Even the cheapest intervention costs two. Open **Recovery planner → Intraday decisions** to see how skipping a marginal offer changes later choices.

![Recovery planner comparing the intraday cost of acting now with waiting](docs/screenshots/intraday-planner.png)

In a separate exploratory replay, I estimated the future value of each remaining slot and budget combination from up to 14 previous booking days. On 270 historical days this earned **2,080.2 simulated units** versus **2,025.4 for simple pacing**, the strongest primary comparator at nominal effectiveness. The difference was 0.203 units per day, below the predefined one-unit threshold. The adjusted interval for the total difference was −258.45 to 355.51. Pacing also caught 112 late-arriving severe shipments versus 58. I would keep pacing as the reference and measure intervention effectiveness before spending real money.

[Protocol](docs/adaptive_protocol.md) · [Allocation benchmark](reports/adaptive_allocation_research.md) · [Statistical checks](reports/statistical_validation_final.md) · [Research references](reports/advanced_gap_analysis.md)

## What the analysis found

|Question|Result|Decision implication|
|---|---|---|
|Can the model predict delay?|On the inspected DataCo test period, average precision was **0.8092** and ROC-AUC was **0.7340**.|A high probability alone says little about how many days are at stake.|
|Which orders deserve review?|Across 15,396 rolling orders and 1,654 review slots, weighted ranking found **620** severe delays. Schedule alone found **608** and risk alone found **83**.|Scheduled duration was a strong simple baseline. Much of the gain over risk was available without ML.|
|Did optimization beat a simple policy?|Across five effectiveness assumptions, **no action** was the strongest simple baseline. CVaR tied it at zero by abstaining. At nominal success, greedy earned **1,798.8** simulated units versus **1,765.8** for exact batch optimization.|Solving each batch exactly does not ensure the best outcome across a day.|
|How costly was a wrong assumption?|At half assumed success, the six-hour expected-cost policy lost **2,859.6 simulated units** relative to no action.|The best decision depends on credible evidence about whether recovery works.|

An early low-value intervention can use the last slot before a higher-value booking arrives. A conservative minimum gain can preserve that slot and outperform sequential net optimization. If the later booking never comes, the reserved slot goes unused. The dashboard lets you explore both outcomes.

**Evidence limits.** All DataCo periods are exploratory. Observations measure historical shipping delays. Fees, intervention success and saved days are simulated. The [independent Olist comparison](reports/external_validation.md) evaluated prediction only. There is no measured financial benefit or demonstrated three-day average recovery.

[Historical audit](reports/phase7_independent_audit.md) · [Matched policy comparisons](reports/competitive_advantage.md) · [Effectiveness uncertainty](reports/effectiveness_uncertainty.md) · [Three-day bounds](reports/three_day_feasibility.md) · [Research archive](docs/research_archive.md)

## Architecture

~~~mermaid
flowchart LR
    A[Private historical orders] --> B[Grouped temporal evaluation]
    B --> C[Delay and severity forecasts]
    C --> D[Offline allocation replay]
    D --> E[Aggregate reports]
    F[Synthetic scenarios] --> G[Static demo]
    H[Reviewed comparisons] --> G
    I[Optional local classifier] --> J[FastAPI planner]
    K[Booking inputs and assumptions] --> J
    J --> L[React via Nginx]
~~~

The adaptive solver is an offline research comparison. The interactive planner uses sequential net, service and margin rules. Keep customer identifiers out of uploads. Limit access to localhost and use trusted model files only. See the [controlled pilot](reports/operational_pilot_design.md) before considering a real intervention.

- **Prediction** — Python, pandas and scikit-learn. Chronological order-level evaluation with maturity gaps, calibration checks and within-schedule baselines. The optional local artifact predicts line-level risk.
- **Planning** — FastAPI and multiple-choice dynamic programming. Each arriving batch can choose basic recovery, premium recovery or no action within remaining time, slots and budget. Conditional severity is supplied as a scenario assumption.
- **Dashboard** — React, TypeScript and Vite behind Nginx. The static version serves eight synthetic scenarios and aggregate comparisons under `/pisdr/` without an API. GitHub Pages publishes only the checked static build through a manual workflow on `main`.

[Technical design](docs/product_architecture.md) · [Numerical validation](reports/final_independent_corrections.md) · [Third-party notices](frontend/public/THIRD_PARTY_NOTICES.txt)

## Try the dashboard

With Docker Desktop running, use the following command from the repository root. No private model or dataset is needed.

~~~sh
docker compose up -d --build --wait
~~~

Open [the local dashboard](http://127.0.0.1:4180), choose **Guided demo** and compare normal operations with reduced effectiveness. To enable prediction with your own trusted local artifact, use `docker compose -f compose.yaml -f compose.local.yaml up -d --build --wait`. The model mount is read-only. Use non-identifying inputs. Stop the stack with `docker compose down`.

## Reproduce the checks

Use Python 3.12 in an activated virtual environment and Node.js 24. The browser suite trains a temporary synthetic fixture, serves the production UI on loopback and separately tests the static build. No historical research run is required.

~~~sh
python -m pip install -r requirements-lock.txt -r requirements-api.txt
cd frontend
npm ci
npm test
npm run build -- --outDir dist-local
npm run static
npx playwright install --only-shell chromium firefox webkit
npm run browser:ci
cd ..
python -m pytest tests -q
~~~

On Linux CI, add `--with-deps` to the Playwright installation. Both builds validate TypeScript and compare bundled license notices against installed dependencies. After reviewing a dependency change, run `npm run notices:write` from frontend to refresh the notice. To inspect the static build locally, run `python -m http.server 4190 --bind 127.0.0.1 --directory frontend/dist` and open the printed address.

The [proposed source inventory](reports/staging_inventory.md) documents the reviewed files. Only the checked contents of `frontend/dist` are published to Pages.


Set PISDR_BROWSER to firefox or webkit before running npm run browser:ci to select another browser. Chromium is the default for that script. For optional research replication, place the authorized private DataCo CSV at the location in configs/config.yaml. From the root set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1 and run the following. The scripts regenerate only the new aggregate evidence. Timing columns vary by machine.

~~~sh
python scripts/severity_monitor.py
python scripts/adaptive.py
~~~

[Engineering and load tests](reports/production_engineering_review.md) · [Three-day assessment](reports/three_day_final_assessment.md) · [Earlier release snapshot](reports/publication_readiness.md)

## Publication and data rights

The [pre-release privacy audit](reports/final_publication_clearance.md) records the historical exposure and checks that preceded publication. Keep source records, prediction exports, model artifacts and logs local. The existing Git history contains older outputs outside the proposed inventory.

DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS by Fabian Constante, Fernando Silva and António Pereira (2019), [version 5](https://doi.org/10.17632/8gx2fvg2k6.5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Analysis includes cleaning, grouping, derived delay labels, forecasting and simulation. [Olist's Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) is listed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Only noncommercial comparative statistics are reported. No dataset is bundled or licensed by this project.
