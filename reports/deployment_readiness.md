# Deployment readiness

**Local demonstration ready. Static preview tested. No public deployment.**

Docker Desktop reported healthy API and web containers. Runtime identities were UID 10001 and 101 respectively. Only 127.0.0.1:4180 is published. API and web access logging are disabled. The API serves the existing trusted artifact via a read-only host bind in compose.local.yaml. The default Compose file uses no artifact. Do not mount an untrusted joblib file. Health and readiness are distinct from having a model.

The static build in frontend/dist is a local Pages candidate with relative paths, synthetic examples, aggregate research evidence, fonts and bundled client resources. Directory inspection found no model, raw training file or private configuration. The template contains one synthetic input. Only the contents of this static build should be considered for Pages. Rebuild with npm run static after any normal build as both commands target the same directory. Review licensing, fonts, attribution, screenshots, aggregate suitability and the file list before publication. No deployment workflow was enabled.

Keep the interactive service local. Before multi-user use, add identity and access control, TLS, rate limiting, data governance, production monitoring, dependency and image scanning, pinned image digests and a model lifecycle review. This implementation relies on trusted local users for valid category values and independent booking rows. It does not provide a complete PII classifier. Do not expose the legacy metadata and inference API publicly. A prospective intervention study remains necessary before real decisions.
