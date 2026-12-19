# Additional master archives — 19 Dec 2026

Audited all 952 member files (160 + 400 + 196 + 196) and recorded exact file
hashes, sizes, archive hashes and corpus content counts in [the input inventory](roadmap/latest-master-inputs.json)
and its four member manifests. The two legacy master variants differ in only
two CSS files; they are not independent implementations. Duplicate old
servers, unauthenticated record APIs, scripted chat/voice/agent output,
fake roadmap status, and same-origin notebook eval were not adopted.
The existing authenticated FastAPI/Next.js/PWA remains the primary app.

## Real experimental KeraCore checkpoint

The 50 MB archive contains five raw little-endian float32 arrays with
13,638,656 scalars (54,554,624 tensor bytes) plus a 6,144-entry vocabulary
and a config describing a four-token mean-embedding model, 1,024-dimensional
embedding and hidden layers. The alternate vocabulary is **not** used.
The archive's claimed training steps and losses are supplied metadata only,
not independently reproduced; the synthetic training corpus is not human-reviewed.

KeraHub now accepts the exact original archive via an explicit file picker.
The full archive is SHA-256 pinned; the seven expected deflate ranges are
size bounded, decompressed and checked against independent SHA-256 hashes.
Only the verified vocabulary, config and five tensors are written to
IndexedDB with a consent prompt. No archive executable code or other data
is run or stored. The browser compiles a separately authored WebAssembly
matrix-vector kernel at build time using WABT and performs actual float32
tensor inference in a worker with f64 accumulation. The default greedy
decoder uses actual next-token logits, explicitly permits EOS, rejects
all-unknown input and counts vocabulary tokens (some entries contain spaces).
It is a continuation model, not an instruction-following chat model;
it is deliberately separate from Hybrid and upstream chat models.
Offline reload uses cached WASM and verified persisted tensors, not a
server or synthetic answer. File storage may be evicted or refused by
the browser. Model weights are not committed or hosted; import the supplied
archive once per browser origin.

Local validation:
```sh
KERALLM_CORE_ZIP=/absolute/path/KeraLLM-master-50mb.zip pnpm --filter @kerallm/web test
KERALLM_CORE_ZIP=/absolute/path/KeraLLM-master-50mb.zip pnpm --filter @kerallm/web test:browser --grep KeraCore
```
The normal CI exercises the real compiled WASM arithmetic and rejects wrong
archive input. Live weight inference is opt-in because the uploaded archive
is not in Git.

## Data and branding

The 180k synthetic sentences contain 130,742 distinct texts; 20k dialogue
rows contain only five distinct input/answer pairs, and 20k Manglish rows
only ten distinct pairs. The other pack's 1,540 generated benchmark rows
contain only 110 distinct question/reference pairs. These are not independent
benchmark evidence. All corpus/template/dialect assets are inventoried, not
admitted to supervised training, live quality metrics or regional language claims.
The 110-entry lexicon is imported as a clearly labeled unreviewed seed practice
deck in KeraLearn with local search, reveal, supported device speech and
self-reported familiar-card persistence/reset. It is not a reviewed dictionary.

The directly uploaded KeraLLM-branded 1280×640 WebP is used for Open Graph and
Twitter share metadata. Canonical metadata defaults to the supplied branding
domain kerallm.in and is configurable with KERALLM_SITE_URL; deployment and DNS
are not asserted. The duplicate poster/card assets are not publicly deployed.
