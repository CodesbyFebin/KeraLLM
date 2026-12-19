# p99 audit response — 2026-12-19

Scope: checked-in KeraLLM workspace and GitHub Pages build, not the separate
uploaded design archives or their unprotected standalone servers.

| Finding | Disposition |
| --- | --- |
| Production KeraLLM chat checkpoint | Not released. Workspace and model identity explicitly separated on home, Studio and chat history. SmolLM2 and Qwen are upstream weights; GGUF filenames are unverified. Chrome and gateway checkpoint identity are not asserted. KeraCore is an experimental .f32 runtime, incompatible with wllama. |
| Corpus | Existing verified corpus profile: 321 rows, 1,863,266 characters; SHA-256 9f01bad6b7d11230579e3020a5162a86c66557c9e1c572037e0196a15d0a8090. Independent full-document recount: 357,043 tokens (0.357% of 100M; 0.0714% of 500M), with the tokenizer SHA matching the checked-in in-domain benchmark, tokenizers 0.23.3 and special tokens disabled. The earlier 451,032 count is not reproduced; differing tokenization inputs or methodology may explain it. The exact report is in training/v3/verification/cpt-token-profile.json. 100M and 500M are planning targets, not proof of sufficient training. |
| Notebook arbitrary JavaScript | The integrated notebook was an explicit-run Pyodide worker, not the archive's page-origin new Function or Python transpiler. Worker isolation alone was insufficient. Both Studio and authenticated notebook editor now broker execution into an opaque-origin iframe with no same-origin privilege, restrictive CSP, a one-run worker, capped output/runtime, and no ambient JS globals exposed to Python. No user source is run on import. |
| Unauthenticated records | The cited /api/records endpoint is not in the integrated API. Actual /lab datasets/notebooks require bearer identity and owner checks; added negative and mutation regression checks. |
| Pages threading | Already documented: Pages does not supply COOP/COEP; the checked-in ONNX/wllama configuration explicitly uses one thread even on Next.js. No measured single-vs-multi speedup claim. |
| SW installation | Already repaired: essential shell is atomic, optional assets individually retried, visible status and real fault-injection test. |
| Mockup figures | Unreleased design references are not authoritative telemetry. The integrated training/bench screens disclose offline results/fixtures; no claimed production training, leaderboard or prize. Do not import standalone mockup assets as product telemetry. |
| Pages CSP | Already enforced by meta CSP; Studio's SQL runtime requires weaker eval policy. Notebook iframe has a stricter independent policy. Pages cannot set arbitrary response headers. |
| Giant App.tsx / vendored repos | No tracked App.tsx or deps tree on audited main. Alternate archive is not the deployed source; modularization of Studio remains incremental. |
| Dependency posture | Direct web versions now exact, pinned lockfile retained, direct installed package license check and vendored-tree/submodule gate, plus dedicated CI npm-compatible pnpm audit and pip-audit. The first local pnpm audit found two high and two moderate findings; pinning the existing patched PostCSS 8.5.35 across consumers returned no known vulnerabilities in the repeat scan. Local pip-audit initially found 24 advisories, including MCP 1.29.0 and PyJWT 2.13.0. After installing MCP 1.30.0 and PyJWT 2.15.1 and raising the declared minimums, the repeated scan reported four remaining findings, all in PyMuPDF/VTK already installed in the wider execution environment and not declared KeraLLM dependencies. The first clean GitHub Actions dependency scan identified 42 Pillow 12.3.0 advisories with a patched 13.0.0 release. The app minimum is now 13.0.0 (already installed and exercised in the local API suite); the follow-up CI scan is required. Python dependency ranges and optional GPU/training extras are not a fully pinned or audited supply chain. Transitive licence and dataset/weight rights review remain necessary. |

## Corpus next gate

Run with the actual private/sourced artifacts (not published by this command):

```bash
python -m pip install -r training/v3/requirements.txt
python training/v3/profile_cpt_tokens.py path/to/ml_clean.parquet path/to/kerallm-bpe-32k.json --output cpt-token-profile.json
```

Acquire licensed data with provenance, deduplicate across sources, use held-out
dialect/Manglish splits, audit PII and rights, and independently validate counts
before a CPT run. Do not substitute repeated epochs for unique new training
data. No upstream data availability, permission, budget or GPU is assumed.
The earlier in-domain fertility and Stories-15M smoke numbers are not a
KeraLLM model accuracy or production throughput benchmark.

## Notebook security boundary

Notebook input is still untrusted. The parent fetches the fixed sandbox document through its service-worker cache and assigns it to a sandboxed srcdoc; this avoids opaque-frame navigation dropping service-worker control offline. The parent never evaluates cell code and
only fetches a fixed list of local runtime assets without cookies; it supplies
the selected dataset and cells, not workspace credentials or storage handles.
The opaque frame cannot access parent DOM/storage, and its blob worker has
a deny-network CSP and an in-memory runtime-only fetch implementation.
Python is real CPython/WASM. The sandbox is disposable and bounded by run
timeout/output; it is not a malware analysis environment or a proof against
browser bugs, resource exhaustion, or disclosure through intentionally printed
output. Do not execute unknown code on confidential data.
