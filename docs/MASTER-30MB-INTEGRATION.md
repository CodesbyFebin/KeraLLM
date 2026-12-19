# Master 30 MB pack integration

The supplied `kerallm-master-30mb.zip` is **29,870,633 bytes**.
See [the complete SHA-256 member inventory](roadmap/master-30mb-inputs.json).
All integration is in the existing KeraLLM monorepo; this archive does not
replace the authenticated FastAPI, Next.js, Studio or KeraLab stack.

| Source | Treatment |
| --- | --- |
| 14-district, 24-topic gazetteer | Imported verbatim; searchable bilingual offline prompt explorer in KeraTools (336 combinations). No claim of current local information. |
| 30,000 generated SFT rows | Audited file/row hashes, IDs and prompt uniqueness; excluded from training. |
| 8,000 generated evaluation rows | 4,012 distinct prompt texts; excluded from quality scoring. |
| 35 supplied gate cases | Imported as unreviewed candidate lexical diagnostics, not a native-validated benchmark. |
| 336 boilerplate SEO pages | Audited, not deployed as rankable content; use the district explorer rather than duplicating pages with little original content. |
| 84 image assets | Inventoried; no provenance/licence supplied for deployment. Not added to public assets. |
| Node server, static router, React workspace | Audited; not deployed, because prior real gateway controls/auth and existing inference routing must remain authoritative. |
| Compile pipeline and proposed Qwen/Gemma builds | Targets documented; stricter local file/hash and lexical gates added. No generated or downloaded weights. |
| JS/Python SDK | Adapted to existing bearer-authenticated gateway, using real session operations and NDJSON chat. |

## Check a browser candidate

The upload proposes AlphaEdge trimmed-vocabulary Qwen3 and Gemma sources,
distinct MLC libraries per quantization, and ONNX exports. These candidate model
identities, licenses, architecture support and published artifacts have **not**
been verified in this environment. No speculative model URLs are registered.

The operator must obtain and pin an immutable source revision, verify source
licence and build with compatible pinned MLC/TVM or ONNX exporter tooling.
The build scripts in the archive were not blindly executed; the MLC path
assumes tools and source exist, and the ONNX exporter/quantizer is version
dependent. The archive's original verifier could report PASS with no artifacts.
The integrated verifier instead fails closed:

```bash
python -m training.browser_release.gates verify /path/to/candidate /path/to/manifest.json
```

Manifest is external to the candidate directory, with `variant` (one of
`mlc-q4f16`, `mlc-q4f32`, `onnx-q4`, `onnx-q8`), immutable 40- or
64-hex-digit source `revision`, and `files` mapping every relative path to
a full independently obtained SHA-256 digest. MLC requires config, tokenizer,
tensor-cache, shards and the candidate's own `model.wasm`; the verifier checks
expected context, quantization, header and a 300 MB cap. ONNX requires config,
tokenizer, matching quantized graph and an installed real ONNX checker, rejects
external-tensor graphs, and applies the 90 MB q4 target. File integrity does
not establish semantic correctness, a valid model, or executable WebGPU
compatibility. The verification output always leaves release readiness false.

## Real evaluation

Set the existing `VLLM_BASE_URL`, `VLLM_MODEL_NAME` and if needed
`VLLM_API_KEY` outside source control. Run the same 35 candidate cases on
the base and candidate separately.

```bash
python -m training.browser_release.gates run-live base.json
# Configure candidate provider and run again:
python -m training.browser_release.gates run-live candidate.json
python -m training.browser_release.gates compare base.json candidate.json
```

No configured model means a nonzero exit and no result. Lexical scores use raw
provider outputs and NFC; missing outputs fail, empty required-keyword rows
need manual review, forbidden text blocks comparison. The comparison
recomputes metrics on identical case hashes and enforces the provided 5-point
overall and 10-point category regression thresholds. Receipts are not signed
or independently attested. Tokenizer roundtrip, chillu/conjunct correctness,
translation quality, device tests, artifact/source license and native review
remain separate release gates. No inference result or benchmark was fabricated.

## SDK

```python
import os
from agents.sdk import KeraLLM
with KeraLLM("http://127.0.0.1:8000", token=os.environ["KERALLM_TOKEN"]) as client:
    session = client.create_session("Malayalam chat")
    for event in client.chat(session["id"], "നമസ്കാരം"):
        print(event)
```

```javascript
import { KeraLLM } from "./sdk/kerallm.mjs";
const client = new KeraLLM({base: "http://127.0.0.1:8000", token: process.env.KERALLM_TOKEN});
const session = await client.createSession();
for await (const event of client.chat(session.id, "നമസ്കാരം")) console.log(event);
```

Use the deployed gateway HTTPS URL in production. Both clients reject
non-loopback cleartext endpoints, do not follow redirects, and fail if the
stream ends without a completion event. Session isolation and actual HTTP
requests are tested; live model inference requires a configured provider.

## Ecosystem homepage reference

The supplied ecosystem screenshot informs the unified teal-sidebar home at
`/`, with real module links, search, a browser-capability panel, and the
Storage API's actual origin usage/quota estimate where available. No fake user
identity, storage-plan numbers or "all working" claims are displayed. The
previous authenticated cloud chat is preserved at `/cloud` and linked from the
home and Studio. The existing `/voice`, `/settings`, `/lab` and local Studio
remain accessible. The screenshot is a visual reference, not a claim of model
or service readiness.
