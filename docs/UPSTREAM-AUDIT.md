# KeraLLM upstream audit — 19 December 2026

The two supplied lists contain 200 numbered references and 146 distinct case-insensitive GitHub paths. The source-file SHA-256 values and all row/category references are preserved in [candidate inventory](roadmap/upstream-candidates.json). The [audit record](roadmap/upstream-audit.json) gives a disposition and evidence per name; KeraHub displays and exports that snapshot offline. Claims in the uploaded lists about rankings, speed, hardware, languages, costs, or competitor weaknesses are **not accepted as evidence**.

## Results and policy

- 108 submitted repository paths were verified (including GitHub redirects).
- 38 submitted paths returned 404 or were inaccessible. For 27 of those, a related/corrected candidate was independently verified. Related alternatives are not proof of project identity; 11 remain unresolved.
- 5 newly integrated package dependencies: DuckDB WASM, Apache Arrow JS, Polars, safetensors and Indic Shift. 10 names map to existing integrations (including indirect packages and protocol implementations), 8 to existing optional recipes/services. 83 references only, 25 require license review, 4 archived references, and 11 unresolved. These decisions sum to 146.
- GitHub repository-level metadata is a starting point, not a security review of the source tree, a license opinion, model/dataset release permission or proof of an application integration. A 404 is not proof the project does not exist. GitHub API rate limits returned 403 for some requests; public repository page metadata was used as a fallback. No bulk clones or third-party install scripts were executed.
- Restricted, unspecified or complex licenses are not imported. Alternatives to existing runtimes are not installed just because they exist. GPU training, live STT/TTS, distributed serving, external storage, and agent orchestration require operator configuration and relevant real tests.

## New working workflows

### KeraLab: DuckDB and Arrow

Open Studio → KeraLab. Import CSV, JSON array or JSONL using the existing local dataset control; run a single SELECT/WITH SQL statement against the transient table named **dataset**. Example:

    SELECT district, sum(CAST(amount AS DOUBLE)) AS total
    FROM dataset GROUP BY district ORDER BY total DESC

CSV columns are strings; consistent JSON numeric and boolean columns retain scalar types. Nested or mixed fields become JSON text; missing cells are null. Limits: 5 MiB original dataset, 50,000 rows, 128 SQL columns, 10,000 query characters, 200 returned rows, 200,000 JSON preview characters, 5 MiB Arrow output, 60-second worker timeout, 128 MiB requested engine memory limit. Export actual Arrow IPC stream or JSON; BIGINT values are losslessly exported as strings in JSON. The worker is terminated on completion/stop/reset; the existing local dataset persists in IndexedDB, not the SQL result. SQL has no write access to the persisted dataset and external access and extension auto-load/install are disabled and configuration locked before importing Arrow data. The user-authored SELECT boundary is not a substitute for sandboxing arbitrary remote SQL.

The pinned stable packages are @duckdb/duckdb-wasm 1.32.0 (MIT) and apache-arrow 17.0.0 (Apache-2.0). The same-origin single-threaded exception-handling WASM asset is about 33 MiB; only explicit SQL execution fetches it. Browsers without WASM exception handling fail closed; the upstream MVP exception path produced an invalid runtime error during testing, so it is not shipped. The service worker caches the asset and its worker on successful requests; browser storage eviction, an incomplete first download, or a changed app build can require downloading again. Existing inference and Python WASM caches remain independent. License and notice files are published with the Studio assets.

### KeraTrain: corpus and checkpoint preflight

Install the existing corpus requirement set, now including the pinned Polars and safetensors releases:

    pip install -r training/v3/requirements.txt
    python training/v3/profile_artifacts.py corpus /path/to/ml_clean.parquet --output corpus-profile.json
    python training/v3/profile_artifacts.py weights /path/to/model.safetensors --output weights-profile.json

Polars streams actual Parquet aggregates (exact duplicates, null/blank coverage, Unicode Malayalam-block counts, license declarations); reports contain no document text. Safetensors validates and reads the header and file digest without running arbitrary code or allocating model tensors. Both reports contain a SHA-256 hash, package version and explicit limitations. The saved [corpus profile](../training/v3/verification/corpus-polars-profile.json) uses the prior local 321-document corpus: 1,863,266 characters, 1,563,172 Malayalam-block characters and 0 exact duplicate nonempty rows. These are aggregate data checks, not model quality or a verified license grant.

### KeraTrain: Indic Shift tokenizer comparison

The official Indic Shift 1.0.0 wheel includes its 131K / 262K tokenizer artifacts and reversible transform. Keep the current model tokenizer unchanged: raw Indic Shift tokenizer JSON is not a drop-in substitute for the wrapper or for existing weights.

    python training/v3/tokenizer/compare_indic_shift.py --parquet /path/to/ml_clean.parquet --sentences 1000 --baseline /path/to/kerallm-bpe-32k.json --output comparison.json

The [measured comparison](../training/v3/verification/indic-shift-comparison.json) uses the first 1,000 eligible lines from the existing local corpus (not held-out and in-domain for the KeraLLM tokenizer). Results: Indic Shift 131K 2.577734 tokens/word, Indic Shift 262K 2.293433, uploaded KeraLLM 16K 2.149163, uploaded KeraLLM 32K 1.883779. All four achieved 1000/1000 exact round trips on these samples. The benchmark measures tokenization only; different vocabulary sizes and in-domain selection preclude superiority or model-quality claims. The CI also checks actual stateful streaming decode for Indic Shift on Malayalam, mixed script, digits and emoji.

## Reproduce

    python scripts/check_upstream_audit.py
    python scripts/refresh_upstream_metadata.py --output /tmp/kerallm-upstream-refresh.json
    cd training/v3 && python test_profiles.py && python tokenizer/test_indic_shift.py

The online refresh writes a separate public-metadata snapshot for review, never installs code, and never updates the curated dispositions automatically. The normal CI check is offline and verifies coverage, references, evidence files, and exact declarations for each newly integrated package. Real browser tests cover DuckDB WASM, Arrow IPC, disabled external access, offline SQL replay and the audit catalog. Real Python tests create a Parquet file and safetensors file, check measured results and reject malformed weights. No new claims of real-time voice, GPU training, or any of the 146 upstreams being fully integrated.
