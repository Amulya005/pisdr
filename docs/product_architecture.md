# PISDR product architecture

The Vite build serves React and TypeScript, Inter and SVG charts. Nginx exposes only 127.0.0.1:4180 and strips /api/ before passing requests to FastAPI. The browser holds one active batch in component memory. Selecting an example replaces it. Refresh resets it. The static build uses relative URLs and local examples without inference or free-form parameter controls.

## Contracts

* GET /api/ready indicates that simulation is available. The separate prediction flag checks the existing artifact loader. Legacy /api/health, /api/model and /api/predict reach the original mounted app. Standalone pisdr.api:app and Streamlit remain separate entry points.
* POST /api/batch accepts UTF-8 CSV with the exact frontend/public/template.csv headers. Send the file directly with text/csv. It returns normalized booking fields for the requesting local browser to submit as JSON. No arbitrary columns, missing fields or duplicate headers. One calendar date, 1–50 independent lines, 64 KiB request ceiling. Never provide identifying fields or use free-form values containing personal data. Category validation is not a complete identifier detector.
* POST /api/simulate accepts settings plus optional bookings. Pydantic models in src/pisdr/product.py and frontend/src/types.ts describe the boundary. Use the direct development server /docs for interactive requests. Unknown configuration keys fail validation. Controls bound slots to 30, budget to 200 and each integer fee to 1–20. Client requests are debounced and superseded requests aborted. JSON and CSV downloads contain only aggregates and settings.
* A real booking uses the trusted local artifact, existing feature frame and conformal set classifier. The model estimates line-level late probability. Booking severity is a supplied conditional duration between 1 and 6 days. It is not inferred. Rows are separate decisions, so consolidate duplicates before upload. The app has no customer or order identifier fields.

## Allocation

Use the minute of booking and hours remaining, round up to the decision interval, subtract additional wait and enforce basic and premium windows of zero and 24 hours. Each batch competes only for unspent resources. Earlier decisions are irrevocable. The pre-existing exact dynamic program now accepts an optional pair of positive integer fees. Default calls retain the original prices.

For delay probability p and effective action success s, expected days are p times s times the smaller of supplied severity and the one-day or three-day action cap. This is a point-scenario approximation. Expected net units are five times days less the fee and failure penalty times (1 − p s). No action costs zero. The margin objective suppresses choices below two net units. Service maximizes days even when net value is negative. Budget constrains fees alone. Each alternative solves independently with the same limits.

A stress multiplier scales success after nominal allocation. The replan switch also applies that stress when selecting actions. Each sensitivity chart fixes the resulting portfolio, including outages, and evaluates the same affine formula across success multipliers. Break-even equals fixed fee and failure exposure divided by full-scale gross value. A missing threshold means zero gross value, and a threshold above 100% is unreachable on the slider.

## Evidence boundary

scripts/product_demo.py uses deterministic synthetic inputs and reads only the six-hour aggregates and nominal paired intervals from Phase 13. The generated demo.json contains no model, observed order rows or hindsight oracle. Historical text and tables summarize prior reports. Do not feed research outcomes into the planning route. The static build ships only the frontend, fixture and synthetic template. No training, deployment or external telemetry runs from the dashboard.


## Release audit additions

The Python result includes days_per_attempt, null with no intervention, and half_savings at half the current success multiplier with actions fixed. Both are included in aggregate exports. The executive recommendation compares the proposed plan with withholding its actions. This is a local comparison and never executes an intervention. Responsive tables use labeled fields in narrow containers. Static selection uses the Vite pages mode directly, with no dependency on an environment file.
