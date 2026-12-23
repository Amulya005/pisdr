# Local performance review

Measured through Nginx at 127.0.0.1:4180 using scripts/product_benchmark.py and the existing local model. One warm-up and 30 consecutive requests per payload using a persistent HTTP client. P95 is the 29th sorted duration. Times include response transfer and exclude parsing and browser rendering.

|Simulation payload|Median ms|P95 ms|
|---|---:|---:|
|36 synthetic bookings|10.03|11.22|
|One model-scored template row|24.87|28.77|
|50 copies of the synthetic template|32.62|43.07|

The model tests used maximum budget and slots. They exercise batch throughput on repeated inputs, not diverse operational traffic. The dashboard debounces live requests by 120 ms. A single desktop Playwright navigation through first example display and font readiness took 284 ms. This includes a bundled example, not the completion of a server prediction.

The Pages build produced 247.77 kB JavaScript (78.67 kB compressed estimate), 9.94 kB CSS (3.27 kB compressed estimate) and 96,952 bytes of example JSON. The API is limited to 1 GiB and 1.5 CPUs, web to 128 MiB and 0.5 CPU. These are configured ceilings, not measured peak consumption. No concurrency, saturation or uptime claim follows from this sequential test.
