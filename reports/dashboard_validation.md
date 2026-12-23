# Dashboard validation

The existing project environment ran 167 Python tests in 14.25 seconds with zero failures and one existing Starlette/AnyIO deprecation warning. This includes 146 earlier tests plus 21 new cases. Tests exercise custom-fee exactness against exhaustive enumeration, constraints, zero resources, expiration, objectives, fee reconciliation, break-even, stressed success and replanning, invalid settings, malformed and oversized CSV, safe errors and model absence.

Five React component tests passed in 2.79 seconds. They cover synthetic totals, filtering, chart measures, historical stress selection and margin opportunity cost. One initially ambiguous text assertion was narrowed to the opportunity-cost explanation. The TypeScript production and Pages builds succeeded. Streamlit AppTest rendered the unchanged dashboard with zero exceptions.

The application is a local planning prototype. Validation covers implementation and reproducibility, not future statistical performance or the validity of intervention assumptions. The static fixtures can be regenerated with the existing Python environment using scripts/product_demo.py. Browser checks are documented in browser_test_results.md.
