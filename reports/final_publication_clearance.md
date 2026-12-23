# PISDR publication clearance

Remote and history inspection 2026-12-22. Final local verification 2026-12-23. Local branch feature/recovery-optimization. This review supersedes earlier release recommendations. The repository is already public.

|Decision|Disposition|Reason|
|---|---|---|
|Advance the public source branch as it stands|**NO-GO**|Both public tips at inspection contained the granular lot predictions and log. Only the two local index removals are staged. The rest of the advanced work remains unstaged.|
|Reviewed source inventory in isolation|**GO for the proposed source inventory**|217 files were checked without the two retired paths, datasets or models. This list cannot change existing tracking or remove historical copies.|
|Static website content under /pisdr/|**GO for the reviewed static artifact only**|Two builds produced identical approved files. Browser tests exercised a files-only server with no API or off-site requests.|
|Deploy now|**NO-GO**|No authorization. Upload and deploy remain disabled. The public repository API reported has_pages false and the site URL returned 404. No live site's contents can be certified.|

## Exposure already present

The GitHub connector confirmed public visibility and matching branch tips for [main](https://github.com/Amulya005/pisdr/commit/da549215db8eb346643d13ec169ce5ea42d5da93) and [the hardening branch](https://github.com/Amulya005/pisdr/commit/7c9f73168592716d242ecde4a735be7444696a52). Public API metadata reported no tags and zero forks at inspection. This gives no assurance about other copies.

The complete local non-shallow history reachable from all refs contained 19 commits, 88 trees and 167 unique file blobs. The audit enumerated object paths and inspected blob and commit text with credential, email, local path and identifier checks. Both tips reference the same lot and log blobs. No raw dataset, saved estimator, private key, working credential or personal filesystem path was identified in reachable file content. The reviewed hits were a URL slug, placeholder addresses on example.com, Python matrix multiplication, test patterns and a container temporary path. Schema names in loaders and privacy tests are intentional. One personal email appears in author or committer metadata across 18 commits. It is deliberately omitted here. Use an account-provided noreply identity for future commits if desired. This does not change old metadata.

These are bounded findings. No inspection of private GitHub secrets, deleted remote refs, cached views, other people's clones or third-party mirrors was performed. Pattern matching cannot prove absence of secrets. Screenshots were checked for embedded text and EXIF metadata and pinned alongside reviewed fixtures. This was not a new manual pixel-by-pixel privacy review.

### Retire from future tracking, retain locally

* **reports/dependence_lot_probs.csv** first appears in 4e73ffa and changes in 97740c4. The earlier blob 7d1306c6 has 8,335 lots over 45,130 source lines. Current blob 3dec6f1f has 8,336 over 45,133. Both contain 2,332 single-line groups. The field n_orders counts rows, not distinct orders. Date, region, product category, units, schedule, late outcome, set classification and multiple precise scores create linkage risk even without customer names or order IDs. Treat the export as individual-granularity research output. [Pooled replacement](dependence_summary.csv) reports only a whole-population count and means. It was calculated from the existing local file without training. The revised generator no longer writes granular results. A 30-lot minimum guards against accidentally summarizing tiny input runs. This heuristic does not guarantee anonymity.
* **reports/sensitivity_run.log** first appears in 32ba5ff. Blob c1301859 contains 5,178 bytes of aggregate console output including timings and an older 8,335-lot count. No direct identifier, credential, local user path or individual prediction was found. Retire it for provenance and future log hygiene. Keep [the analysis](sensitivity_analysis.csv) and [interpretation](sensitivity_summary.md). Do not silently update old experimental results.

### Authorized index remediation completed 2026-12-23

Only the two report paths were removed from the local Git index with git rm --cached. Both files remain on disk, ignored by the explicit rules in the working .gitignore. The ignore rules themselves remain unstaged. Include them in a separately authorized source release. The staged diff contains exactly two deletions. Both paths remain in HEAD at da54921.

|Local file|SHA-256 before, backup and after (identical)|
|---|---|
|reports/dependence_lot_probs.csv|2250ed86149e184908d51615a081843fa207a119f9242476d94e9be7c904e29f|
|reports/sensitivity_run.log|ca8864b3a26d900d14ee523fba76d0805ad43e65264941e2df3894951a183c5e|

The following procedure is preserved for the audit trail. Do not repeat it on the remediated index. A private backup was verified outside the repository. No commit, push, history rewrite, visibility change or deployment occurred. Older versions remain recoverable as described by [GitHub](https://docs.github.com/en/repositories/working-with-files/managing-files/deleting-files-in-a-repository).

~~~powershell
$ErrorActionPreference = 'Stop'
if ((git branch --show-current) -ne 'feature/recovery-optimization') { throw 'Unexpected branch' }
$files = @('reports/dependence_lot_probs.csv', 'reports/sensitivity_run.log')
$backup = Join-Path $env:LOCALAPPDATA ('PISDR-private-' + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $backup | Out-Null
$before = @{}
foreach ($file in $files) {
    git check-ignore --no-index --quiet -- $file
    if ($LASTEXITCODE -ne 0) { throw "Missing ignore rule for $file" }
    $before[$file] = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
    $copy = Join-Path $backup (Split-Path -Leaf $file)
    Copy-Item -LiteralPath $file -Destination $copy
    if ((Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash -ne $before[$file]) {
        throw "Backup verification failed for $file"
    }
}
Write-Output $backup
git rm --cached -- reports/dependence_lot_probs.csv reports/sensitivity_run.log
if ($LASTEXITCODE -ne 0) { throw 'Index removal failed. Stop without forcing it.' }
foreach ($file in $files) {
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $before[$file]) {
        throw "Local bytes changed for $file"
    }
    git check-ignore --quiet -- $file
    if ($LASTEXITCODE -ne 0) { throw "Still tracked or not ignored: $file" }
}
git diff --cached --name-status -- reports/dependence_lot_probs.csv reports/sensitivity_run.log
git ls-files -- reports/dependence_lot_probs.csv reports/sensitivity_run.log
~~~

Expect two D entries in the scoped diff, no output from ls-files, and both working copies unchanged. Retain the private backup. Do not use plain git rm or a forced removal. The index guard will continue to block until the separately authorized source inventory is complete. No commit or push is included in this procedure.

After owner approval, the reviewed change must reach main and the other exposed branch must also be addressed. Use an isolated checkout for maintenance of that branch to avoid touching the private working copies. Untracking in one branch cannot change any public tip or purge historical objects. Treat the decision on historical exposure and the personal email as separate owner review items.

### Keep and exclude

The index now contains 74 paths. Of these, 69 are in the candidate list and five are empty .gitkeep placeholders. The remaining 148 candidate files are untracked. See [the complete inventory](staging_inventory.md). All 13 previously tracked CSVs are classified here. Retain the following 12 aggregate tables.

* Coverage and stability by group or feature in coverage_audit, mondrian_audit, importance_stability and stress_tests. The smallest coverage group is a product category with 16 lines. No person-level dimensions were found. Reassess if more dimensions are added.
* Policy and decision comparisons in dataco_policy_comparison, dependence_policy_check, h3_overlap, policy_comparison and policy_regret_summary.
* Scenario totals in recovery_tail, sensitivity_analysis and value_of_information.

Keep historical report Markdown as dated findings. The additional 13 candidate tables are pooled, policy, model, fold, capacity, schedule or interval results including the new dependence summary. The [asset checksums](../docs/reviewed_assets.sha256) cover reviewed tables, synthetic fixtures, JSON, screenshots, notices and fonts. Review every data change before updating checksums. Text hashes normalize CRLF. The checksums are change detectors, not signatures.

Keep the local raw CSV and model joblib plus its metadata private. Exclude all lots, individual predictions, raw orders, runtime logs, archives, credentials, local configuration and caches. Existing data directory placeholders are empty. The proposed source does not include frontend build directories. Use an explicit inventory even though ignore rules cover common private file types.

## Redistribution review

Fabian Constante, Fernando Silva and António Pereira (2019), [DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS, version 5](https://data.mendeley.com/datasets/8gx2fvg2k6/5), DOI 10.17632/8gx2fvg2k6.5. The original publisher lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), allowing sharing and adaptation with credit, license link and change indication. An earlier CC0 reference to a Kaggle mirror is insufficient evidence. Exact mirror identity and the chain of custody of the local file remain unverified. Data were cleaned, aggregated, modeled and used for simulated policy comparisons. Attribution is now included with the documentation and static notices. Privacy rights remain separate. Do not redistribute source rows.

[Olist's publisher listing](https://www.kaggle.com/olistbr/brazilian-ecommerce) specifies [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Licensed reuse requires attribution and noncommercial use, with share-alike terms for distributed adaptations. The research script uses a mirror. Only summary statistics from the separate timing analysis are reported. No Olist records are shipped. Reassess terms before commercial reuse or distributing adaptations. These dataset terms do not grant a license to PISDR code. This is a release risk assessment, not a legal determination.

## Verification and next release gate

Run from the root using the existing environment. The [README](../README.md) provides frontend and browser commands.

~~~sh
python scripts/publication_guard.py --candidate
python scripts/publication_guard.py
python -m pytest tests -q
~~~

After remediation the candidate check and nine targeted privacy and publication checks passed. The index check still exits nonzero with zero outside paths, 148 missing and eight unstaged tracked changes. The full suite below is the prior verified run. It is a separate CI release gate. It checks the current index and unstaged tracked differences, not historical commits. Repeat the history and rights review after any branch changes.

|Local verification|Outcome|
|---|---|
|Python|212 passed both locally and in a separate 217-file inventory copy. One Starlette dependency warning per run.|
|React and TypeScript|10 component checks passed. Type checking passed for both builds.|
|Production and static builds|Both passed with bundled license validation. Independent offline npm install and static rebuild matched all 13 files byte for byte. npm warned about an esbuild install script.|
|Browser checks|Chromium 8 passed, Firefox 8 passed, WebKit 8 passed. Each included /pisdr/ with the API-free scenarios and notices.|
|Static boundary|index.html, one JS bundle, one stylesheet, seven Inter fonts, demo.json, template.csv and THIRD_PARTY_NOTICES.txt only. No model, dataset, credentials, logs, source map or server code found.|

The static site contains synthetic shipment examples and aggregate comparisons. Only frontend/dist qualifies for a future Pages artifact. The source checkout, local server, review archives and historical reports are outside this boundary. Recheck hosted CI and the actual hosted asset set after any future authorization. No expensive experiments were rerun.
