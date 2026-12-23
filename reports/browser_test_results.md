# Browser validation

Playwright with installed Microsoft Edge, one worker. Final run passed 7 of 7 tests in 16.0 seconds against the local Docker app and a separate loopback Vite preview of the static build.

* Desktop overview loaded, JSON and CSV downloads started, archived stress results switched correctly and Olist evidence was reachable.
* The guided scenario flow, outage, adaptive replanning toggle, break-even explanation, zero capacity and empty queue filter worked.
* The model-backed individual form showed conformal evidence. Invalid CSV raised an alert. The valid template loaded and the queue could be sorted.
* Keyboard skip link and mobile navigation worked. All seven mobile sections fit the document width at 390 × 844. Wide tables scroll within their own regions.
* Automated axe checks reported no violations for the selected WCAG 2 A, AA and 2.1 AA tags on the seven default desktop views.
* The static build switched presets and showed unavailable inference without requesting the API.
* A mocked simulation outage displayed a safe retry path, which recovered.

Initial runs found excessive metric rounding and a test racing the asynchronous skip link. Values now use up to two decimal places and the browser waits for the link to exist. Automated checks do not replace human screen-reader review, real-device testing, or Firefox and Safari coverage.

[Desktop](../docs/screenshots/overview.png) · [Mobile](../docs/screenshots/mobile.png) · [Simulator](../docs/screenshots/simulator.png)
