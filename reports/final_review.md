# Independent product review · phases 20–24

**Verdict:** suitable for local portfolio review and a static demonstration. No publication took place. The live service remains on loopback port 4180 with the existing model mounted read-only. Results below supersede the earlier product test counts. No historical models were retrained.

## Visual findings and changes

The initial browser pass found no page-wide overflow but revealed that select controls could hide long labels and horizontal table scrolling could conceal decisions on phones. Recovery controls now give selectors a full mobile row. The queue and policy comparison switch to labeled records in narrow panels. Full-page captures now retain the navy rail on long desktop views. The decision banner, average per attempt and signed chart regions address the ambiguity between holding a plan and executing it.

The executive summary explains the proposed count, fees, net value versus no action, effectiveness threshold and half-effectiveness consequence. A loss prompts withholding that plan, not an assertion that every alternative loses. Positive regions use a solid teal treatment. Negative regions have red hatching, a minus label and a zero baseline. The no-action curve stays at zero. Charts use a fixed action portfolio. Changing the replan switch recomputes that portfolio before evaluating its sensitivity.

## Screenshot inspection

Reviewed seven sections at desktop 1440 × 900, laptop 1366 × 768 and mobile 390 × 844, plus all eight desktop simulator presets. These are viewport sizes. Each screenshot includes the full document height. The geometry checks in docs/audit/geometry.json found zero page-width or measured control overflow failures. Every table region fit horizontally. No visible collisions, unreadable contrast, spurious gains during outage, missing chart units or clipped selected objectives were observed in the final set.

|Section|Desktop|Laptop|Mobile|Review|
|---|---|---|---|---|
|overview|[View](../docs/audit/desktop/overview.png)|[View](../docs/audit/laptop/overview.png)|[View](../docs/audit/mobile/overview.png)|Recommendation and historical counts are separate.|
|shipments|[View](../docs/audit/desktop/shipments.png)|[View](../docs/audit/laptop/shipments.png)|[View](../docs/audit/mobile/shipments.png)|Input limits and forecast evidence precede the queue.|
|planner|[View](../docs/audit/desktop/planner.png)|[View](../docs/audit/laptop/planner.png)|[View](../docs/audit/mobile/planner.png)|Resource controls and actions fit at each width.|
|simulator|[View](../docs/audit/desktop/simulator.png)|[View](../docs/audit/laptop/simulator.png)|[View](../docs/audit/mobile/simulator.png)|Stress curve and objective comparisons remain aligned.|
|break-even|[View](../docs/audit/desktop/break-even.png)|[View](../docs/audit/laptop/break-even.png)|[View](../docs/audit/mobile/break-even.png)|Zero crossing and failure exposure remain visible.|
|comparison|[View](../docs/audit/desktop/comparison.png)|[View](../docs/audit/laptop/comparison.png)|[View](../docs/audit/mobile/comparison.png)|Mobile cards expose the units and intervals.|
|research|[View](../docs/audit/desktop/research.png)|[View](../docs/audit/laptop/research.png)|[View](../docs/audit/mobile/research.png)|Evidence separates forecasts, history, simulation and hindsight.|

Mobile users must scroll past controls to see the complete curve. Scrollable lists retain a bounded height, so full-page screenshots show their initial rows. Use the application to inspect the remaining records. Automated Edge checks do not cover physical-device behavior, other browsers, assistive technology combinations or every custom setting.

## Decision limits

A synthetic replay can compare choices under assumptions. It cannot establish realized savings or an intervention effect. Conditional severity is entered or invented for demonstration. Real customer data should never be submitted. The archive contains no model. Use an independently trusted local artifact for prediction. No claim of public service readiness, commercial superiority or three days of actual recovery follows.

See [numerical reconstruction](numerical_validation.md), [release checks](release_verification.md), [inventory](staging_inventory.md) and [architecture](../docs/product_architecture.md).
