# GitHub publication readiness

The static candidate passed local checks. Publication remains disabled. Review repository history separately before changing repository visibility.

## Reproduction and results

Follow the [README](../README.md) from an activated Python environment. A fresh directory populated from the [source inventory](staging_inventory.md) contained 183 files before installation, including 124 untracked files, four modified files and 55 unchanged dependencies or references. The check reused the existing Python environment and Chromium installation and installed frontend dependencies with npm ci. It required no Git metadata, private model, environment file or raw dataset.

|Local check|Result|
|---|---|
|Python compilation and pytest|198 passed in the isolated copy and 198 passed in the working tree. One Starlette warning about the deprecated AnyIO BlockingPortal alias per run.|
|React components|9 passed|
|Locked license verification and TypeScript|Passed for both builds|
|Production and static Vite builds|Passed|
|Chromium with temporary synthetic model|7 passed in 13.1 seconds including mobile, keyboard, axe checks, CSV inference, failure handling and static preview|
|Standalone static rerun|Passed after API shutdown. All eight examples under /pisdr/ with no API or off-site requests. This repeats one of the seven checks.|
|Workflow validation|Both files passed actionlint 1.7.10|

Local Windows checks used Python 3.13 and Node 26. Ubuntu Actions with Python 3.12 and Node 24 has yet to run. Local results do not verify a remote installation or hosted Pages routing. No historical experiments were repeated. Intervention outcomes remain simulated.

## Publication boundaries

The only candidate artifact is frontend/dist. Its 13 files comprise HTML, JS, CSS, seven Inter font subsets, synthetic and aggregate demo JSON, a synthetic CSV template and the [notices](../frontend/public/THIRD_PARTY_NOTICES.txt). The footer links to the notices. Both builds compare license text with installed locked packages for React, React DOM, Scheduler, Lucide including Feather, Inter and the Vite browser helper. New runtime packages require review. These terms do not grant a license for the project or datasets.

The manual Pages workflow tests a files-only preview. Upload and deployment each require a deliberate change to a literal false condition and a main-branch run. Keep both gates closed pending explicit authorization. CI has read-only repository access.

The proposed inventory excludes local builds, environment files, raw data, model binaries, caches and run logs. File, CSV schema and credential-pattern checks found no private records or credentials in the proposed set. Pattern checks cannot certify the entire Git history. In particular, reports/dependence_lot_probs.csv and reports/sensitivity_run.log are already tracked outside this proposal. Check redistribution rights and historical contents before opening the repository. A staging list cannot remove tracked files or earlier versions. No staging, commit, push or deployment was performed.
