# A five-minute demonstration

The static preview shows fixed scenarios. It has no model, live controls, file upload or replanning. Instructions labeled **Local only** apply to the running FastAPI version.

Start at [the local overview](http://127.0.0.1:4180). Choose **Guided demo** and advance through the eight presets. Each replaces the active batch. The example contains 36 invented bookings. Historical exposure is a separate rolling DataCo summary.

1. **Normal operations** uses seven of nine slots and 35 of 36 fee units. Expected net value is 11.96 simulated units, with a 77.84% break-even multiplier.
2. **Limited budget** reduces fee authority to 12. Compare the action mix and holds.
3. **Severe shipment delays** changes assumed duration, leaving risk untouched.
4. **Reduced effectiveness** keeps all seven attempts but cuts success in half. The result falls to −15.02. Switch the sensitivity chart between days and failures.
5. **Premium carrier outage** leaves the original plan exposed to a 42-unit loss. **Local only** — Select **Replan with stressed success** to remove that source of expected value and inspect replacement decisions.
6. **Capacity shortage** permits only three interventions.
7. **Expiring windows** adds 36 hours. Filter the queue to Hold and inspect the time and reason.
8. **Excessive conservatism** rejects all actions. The unrestricted net objective would yield 1.36 units under the same scenario.

**Local only** — Try **Shipment intelligence** with the synthetic CSV template or the individual form when a trusted model is mounted. Review probability, conformal status and supplied severity. Use **Recovery planner** to vary fees and capacity. Reset returns to the selected example. The two export formats exclude booking rows.

Finish in **Policy comparison**. At half success, the six-hour expected-cost policy lost 2,859.6 simulated units. In **Research & validation**, explain why a fitted classifier and a simulation cannot establish causal recovery. The static build supports browsing examples and research without uploads or a backend.
