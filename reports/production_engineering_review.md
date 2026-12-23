# Engineering evidence and operating limits

## Delivery path

React and TypeScript use same-origin Nginx and FastAPI. The local proxy binds 127.0.0.1:4180, suppresses access logging, limits bodies to 64 KiB and rate limits /api/ per source IP to 30 requests/s with a 40 request immediate burst, returning 429 above that envelope. Direct API access bypasses proxy controls. The application requires bounded POST length, at most 50 bookings, 30 slots and 200 fee units. It generates opaque request IDs and logs JSON containing ID, status and elapsed time only. Malformed inputs and unexpected failures return generic responses. Existing health exposes optional model identity, schema and training time. Readiness allows synthetic mode when prediction is unavailable.

Base images have floating tags, Python app dependencies include transitive ranges and local pip check passed. Builds use npm ci and package notice validation, non-root users, resource limits and a read-only optional artifact mount. No binary reproducibility, vulnerability clearance or model signature guarantee. Before live use pin reviewed image digests and dependency hashes, verify artifact integrity and provenance, restrict network egress, review log retention, and separate model-serving privileges. Put a TLS gateway with OIDC authentication in front of the service. Validate issuer, audience, expiry and roles, scope tenants, separate read-only simulation from dispatch approval, limit users individually and audit approved actions. Authentication and live dispatch are design proposals only.

## Local sample

Windows host, Docker Desktop Linux engine reporting 12 logical CPUs and 11,921,014,784 bytes of memory. API quota 1.5 CPUs and 1 GiB, web 0.5 CPU and 128 MiB. One HTTPX warm-up and two 32-request bursts separated by two seconds through Nginx. Each simulated the standard 36 synthetic bookings. Validation required HTTP 200, a correlation header and the expected count.

|Concurrent workers|Requests/s|p50 ms|p95 ms|p99 ms|Errors|
|---:|---:|---:|---:|---:|---:|
|1|76.71|12.78|14.46|17.66|0|
|4|79.04|48.75|61.87|67.34|0|

The short bursts fit the proxy burst allowance. Sustained traffic would hit the rate limit. Small samples give unstable tail estimates. API container cgroup memory.peak since startup was 143,224,832 bytes. Docker stats afterward reported 126.8 MiB API and 11.76 MiB web. This measures synthetic planning, not live model throughput. Separately the offline benchmark took 40.23 s including refits. Adaptive decisions took 139.64 ms total for 270 historical days plus shared scenario prep of 639.42 ms. One cold synthetic day traced 107,881 bytes of Python allocations, excluding process footprint and native libraries.

## Reproduce locally

From the root use docker compose -f compose.yaml -f compose.local.yaml up -d --build --wait with an optional trusted private artifact. Run python scripts/portfolio_load.py then docker exec pisdr-console-api-1 cat /sys/fs/cgroup/memory.peak and docker stats --no-stream. Use [README](../README.md) for browser and unit commands. WebKit initially skipped a link during keyboard traversal. A skip button now explicitly focuses main. Firefox required launching outside the local sandbox. Automated axe scans and keyboard checks cannot replace assistive technology review. The enlarged text test uses CSS scaling, not browser-native zoom.

CI checks dependency consistency, attribution, numerical regressions, static boundaries and three Playwright engines with an isolated model. Both workflow files passed actionlint locally. Hosted CI and Pages remain unexecuted. Do not open repository history without reviewing previously tracked lot-level predictions and logs. Only the static frontend directory is a future site candidate. Neither upload nor deployment is enabled.
