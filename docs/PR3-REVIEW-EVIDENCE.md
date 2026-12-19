# KeraLLM 3.0 — review evidence and scope (19 December 2026)

This is an incremental platform, not a claim that all roadmap features or all 146 upstream candidates are implemented. The five new package dependencies in the last upstream-integration commit are not the entire cumulative PR.

## Real offline CPU-WASM inference

The original imported-GGUF Studio test passed with the local SmolLM2-135M-Instruct Q4_K_M artifact. A new opt-in direct browser-engine benchmark measures the same pinned artifact (105,454,432 bytes; SHA-256 `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`) using wllama 4.1.0. Chromium was offline after loading the PWA shell and selecting the local file. AMD EPYC 9V74 Linux sandbox, one engine CPU thread, zero GPU layers. No Mac Mini measurement.

| Prompt | Load | First visible text | Completion wall time | Runtime-reported predicted tokens | Runtime-reported predicted tokens/sec |
|---|---:|---:|---:|---:|---:|
| Say hello in one short sentence. | 1.235 s (shared model load) | 584 ms | 607 ms | 3 | 42.28 |
| നമസ്കാരം | already loaded | 720 ms | 1.869 s | 50 | 41.82 |

The Malayalam output was repetitive and incomplete: `നമസ്കാരം നമസ്കാരം നമസ്കാ`. This verifies actual inference and a token cap, **not Malayalam quality**. First visible text is not necessarily first sampled token; runtime-reported predicted tokens and throughput are not estimated from word counts. One run, no repeated-run percentiles. The separately supplied Stories 15M Q4_0 smoke result is not transferred to this model or independently reproduced here. Qwen3-0.6B Q4_K_M has not been measured; no extrapolated throughput is claimed.

Full [measurement JSON](../training/v3/verification/gguf-cpu-browser-benchmark.json). Reproduce with the immutable model from `apps/web/studio/hybrid.mjs`, after browser installation and Studio build:

```sh
pnpm --filter @kerallm/web build:studio
KERALLM_GGUF_BENCH_PATH=/absolute/path/SmolLM2-135M-Instruct-Q4_K_M.gguf \
  pnpm --filter @kerallm/web test:browser --grep 'pinned 135M'
```

The test checks the full artifact digest, real nonempty output and positive runtime-reported timings. Default CI skips this opt-in artifact-dependent test; local execution passed.

## Corpus scale and expansion

The existing 321-document local Parquet snapshot contains 1,863,266 characters and 185,868 whitespace words. With the uploaded KeraLLM BPE 32K tokenizer, direct measurement gives 357,043 whole-document tokens (1.921 per whitespace word), or 451,031 tokens (2.427 per word) if every whitespace-separated word is independently encoded. The latter disrupts space-sensitive tokenization: it is not the continuous document token budget. The earlier first-1,000-line tokenizer comparison (1.884 tokens/word) is another scope. All are in-domain.

The whole-document count is 0.357% of a 100M-token target or 0.0714% of 500M. The actual CPT token count must use the base model tokenizer and chosen packing/separator policy, after license checks, cleaning, deduplication and holding out validation/test splits. [Reproducible count and hashes](../training/v3/verification/corpus-token-count.json):

```sh
python training/v3/tokenizer/count_corpus.py --parquet /path/to/ml_clean.parquet \
  --tokenizer /path/to/kerallm-bpe-32k.json --output corpus-tokens.json
```

- Phase 1: expand rights-cleared sources to 50,000+ documents; crawl using source rules and deduplicate globally. Retain source/revision/license provenance and native-speaker quality review.
- Phase 2: assess Sangraha, Malayalam FineWeb-Edu and Kaggle Ultimate Malayalam candidate sources for access, license, contamination and measured usable tokens. Source sizes and license eligibility are not verified here. Previously observed HF HTTP 429 means access is uncertain; retry daily during acquisition with backoff and respect Retry-After. No recurring retry job is configured by this document.
- Phase 3: target 100M usable tokens first and 500M as an expansion milestone, counted using the actual CPT base tokenizer. Publish a held-out evaluation and native review before any release claim. GPU access and funds are not yet verified.

## Included vs. not included

| Module | Already present and tested in the cumulative PR | Follow-up / unverified |
|---|---|---|
| KeraLearn | Studio alphabet/vocabulary, locally persisted quiz | Full uploaded 78-item course, bundled audio, richer flashcards and Manglish exercises; proposed `feat/keralearn-v1` |
| KeraVoice | Local speech capability/consent checks; authenticated Sarvam route | Production-grade low-latency duplex voice and live provider validation; proposed `feat/kera-voice-v1` |
| KeraCreate | Real engine request staging from a user brief | Specialized production media models and complete native quality validation; proposed `feat/keracreate-v1` |
| KeraAgents/Cowork | Local task scheduling and configured workflows | Production autonomous agents and audited external connectors; proposed `feat/keraagents-v1` |
| KeraLab | Browser CPython via Pyodide and DuckDB WASM SQL/Arrow; authenticated datasets, notebooks, model cards and scored competitions | Hosted GPU execution, large-scale sandboxed multi-tenant notebooks, full Kaggle feature parity |
| Training | Corpus pipeline, tokenizer comparisons and artifact validation | Corpus expansion (`feat/corpus-expansion`), Nano CPT (`feat/nano-cpt`), checkpoint release and held-out KeraBench results |

Evidence: `apps/web/studio/tests/ecosystem.spec.mjs` runs offline quizzes and actual CPython WASM; `apps/web/lab-tests/lab.spec.mjs` exercises authenticated dataset isolation, Python, real exact-match scoring, and model cards. Existing implementation is not equivalent to full product parity. Pyodide is already installed and tested; a separate archive's licensing judgement is not a blocker to that existing implementation. Neither the 78-item audio course nor rights to redistribute its generated clips have been evaluated for inclusion in this commit.

Keep PR #3 open for review; a new commit requires a fresh CI result.
