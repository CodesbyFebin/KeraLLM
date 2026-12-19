# KeraLLM — training project

The model-training half of KeraLLM. It is deliberately a separate project from the
browser app: the app ships weights and runs inference, this repo builds the data,
the tokenizer, the training runs and the benchmark that decides whether a checkpoint
is allowed to ship.

**What is in here is the machinery.** There are no trained weights, no benchmark
scores and no claimed improvements in this repository. Every number below is either
computed from your data or explicitly labelled as an assumption.

```
kerallm-train/
├── datasets/
│   ├── registry.yaml            every corpus, with licence + verification status
│   ├── pipelines/               normalize · filters · dedupe · manglish · build_dataset
│   ├── validation/              the gate: schema, leakage, PII, fertility
│   └── fixtures/                small synthetic corpus for the offline self-test
├── tokenizer/
│   ├── eval_tokenizer.py        fertility + fragmentation, before and after
│   ├── expand_tokenizer.py      plan/apply a Malayalam vocabulary expansion
│   └── bpe_train.py             dependency-free BPE trainer used by both
├── training/
│   ├── plan.py                  tokens, steps, VRAM, GPU-hours from a config
│   ├── pretrain/cpt.py          continued pretraining launcher
│   ├── sft/sft.py               chat fine-tuning launcher (LoRA or full)
│   └── configs/                 cpt_nano.yaml · sft_nano.yaml
├── eval/
│   ├── generate.py              ask any OpenAI-compatible endpoint for answers
│   ├── perplexity.py            held-out perplexity (API echo logprobs, or local HF)
│   └── test_offline.py          the whole loop against a fake upstream
├── benchmarks/kerabench/
│   ├── tasks.yaml               the suite: 10 tasks, 2 ready, 8 specified
│   ├── metrics.py               exact match · token-F1 · chrF · accuracy · script purity
│   ├── run_bench.py             offline scoring harness
│   └── judge_prompt.md          rubric for the LLM-judge pass
└── scripts/self_test.sh         every stage, offline, on fixtures
```

## Quick start

```bash
pip install -r requirements.txt

make test          # 28 checks, no GPU, no network, no model downloads
```

`make test` proves the plumbing works. It does **not** prove anything about model
quality — for that you need data and GPUs.

## Stage 1 — data

### 1.1 Decide what you are allowed to use

`datasets/registry.yaml` lists every corpus with `licence` and `verified: false`.
Nothing enters training until someone opens the source and confirms: the licence,
the size, whether it still downloads, and whether the terms allow training and
commercial use. `verified_by` / `verified_on` get filled in when that happens.

The registry ships with the sources from the brief — FineWeb-Edu Malayalam,
Sangraha, IndicCorpV2, Aya Malayalam — **all unverified**. That is not caution for
its own sake: a corpus whose licence you cannot name cannot go into a funding
proposal or a commercial model.

### 1.2 Run the pipeline

```bash
# local files only (no network)
python3 datasets/pipelines/build_dataset.py --registry datasets/registry.yaml \
    --out datasets/build --profile web \
    --source local-native-ml=datasets/raw/native_ml.jsonl

# with Hugging Face sources
python3 datasets/pipelines/build_dataset.py --fetch --profile web
```

The stages, in order:

| Step | What it does | Why it matters |
|---|---|---|
| normalise | NFC, chillu folding, zero-width strip, digit/punctuation folding | one canonical form, or the tokenizer learns the same word twice |
| filter | length, script ratio, repetition, boilerplate, function-word presence | removes the 30–50% of a crawl that is navigation and spam |
| dedupe | MinHash (128 perms) + 16×8 LSH banding | web corpora are 30–60% near-duplicate |
| split | hashed by document id | a re-run never moves a document between train and test |
| manifest | counts, config fingerprints, output sha256 | reproducible builds, auditable provenance |

**Profiles.** Web pages and chat turns need different floors. `--profile web` demands
120+ characters and 20+ words; `--profile chat` accepts an 8-character turn, because
a question like "ഓണം എപ്പോൾ?" is a perfectly good training example. Using the web
profile on chat data throws away most of it; using the chat profile on crawled pages
lets in navigation junk. The registry can set a profile per source.

### 1.3 The Unicode trap that eats Malayalam corpora

A naive symbol filter using `str.isalnum()` counts Malayalam vowel signs and the
virama (`്`) as punctuation, because they are Unicode *marks*, not letters. On real
Malayalam text that flags 30–40% of every document as symbol-heavy and silently
deletes the corpus. `filters.py` counts a character as a symbol only if its category
is outside letter/mark/number/space. If you write your own filter, check this first.

### 1.4 Validate before the GPU

```bash
python3 datasets/validation/validate.py --build datasets/build --report datasets/build/validation.json
```

Exit code 1 on any hard failure, so CI can gate on it: empty documents, missing ids,
exact or near-duplicate leakage between splits, and PII (phone, e-mail, Aadhaar-like,
card-like) above a configurable share.

### 1.5 Code-switch data

`datasets/pipelines/manglish.py` transliterates Romanised Malayalam ("njan innu
varam") into script, for building code-switch pairs. It is a rule table plus a
lexicon of the words that actually appear in chat — it is **not** a translator.
Common function words come out right; rare words go through letter rules and need
review. Set `transliterate: true` on a source in the registry to apply it during the
build, and spot-check a few hundred lines with a native speaker before you trust it.

## Stage 2 — tokenizer

Measure first. Malayalam is agglutinative: a tokenizer trained mostly on English
splits one Malayalam word into 5–7 pieces, which costs you that much context and
compute for the same text.

```bash
# fertility + fragmentation for any tokenizer.json
python3 tokenizer/eval_tokenizer.py --tokenizer path/to/tokenizer.json \
    --corpus datasets/fixtures/sample_raw.jsonl --report tokenizer/fertility.json

# train a candidate and compare it in the same table
python3 tokenizer/eval_tokenizer.py --corpus <corpus.jsonl> --train-bpe 16000
```

The two numbers that matter:

- **tokens/word** — below ~2.2 is good, above ~3.0 means the vocabulary is wrong for the language
- **fragmented share** — the fraction of words split into more than one token; below 25% is healthy

Then plan the expansion:

```bash
python3 tokenizer/expand_tokenizer.py --base tokenizer/base/tokenizer.json \
    --corpus <corpus.jsonl> --add 16000 --apply --report tokenizer/plan_16k.json
```

It mines clean Malayalam pieces, drops anything the base already has, adds them,
**re-measures**, and refuses to bless the result if tokens/word did not improve
(exit code 3). The 16k figure from the brief is a starting point, not a target —
the plan tells you what your corpus actually supports.

After expanding, resize the embedding matrix and keep the new rows trainable:

```python
model.resize_token_embeddings(len(tokenizer))  # new rows are random
# then continued-pretrain long enough for them to converge
```

## Stage 3 — training

Model tiers, **as proposed** (none of these are trained yet):

| Tier | Params | Target | Note |
|---|---|---|---|
| Nano | 0.6B | browser (WebLLM) | the one to build first |
| Mini | 1.7B | browser + mobile | needs a smaller quantisation to fit |
| Lite | 4B | desktop | |
| Core | 7–8B | workstation / server | |
| Pro | 17B | GPU server | |
| Max | 105B | distributed | a different project, not a fine-tune |

Always dry-run before touching a GPU:

```bash
make plan-cpt     # → tokens/step, optimizer steps, VRAM, GPU-hours
make plan-sft
```

Real output for the shipped Nano CPT config:

```
  run plan · Qwen/Qwen3-0.6B · full_bf16_adamw
  parameters             0.6B
  tokens per step        524,288          (4096 × 8 × 4 × 4 GPUs)
  target tokens          2,000,000,000
  optimizer steps        3,814
  weights VRAM           ~9.6 GB
  GPU-hours              ~22.2 (at 25,000 tok/s/GPU — assumption)
  wall clock             ~5.6 h
```

The token arithmetic is exact. The throughput is an **assumption** written into the
config (`assumed_tokens_per_second_per_gpu`); measure it with one real step and
update it, or the GPU-hour total is fiction. Cost follows from whatever rate you
actually pay — do not quote a rate you have not been invoiced at.

## Stage 4 — KeraBench

The harness scores predictions; it never generates them, so scoring is reproducible
on any machine.

```bash
python3 benchmarks/kerabench/run_bench.py --list
python3 benchmarks/kerabench/run_bench.py --predictions <dir-or-file> --out benchmarks/kerabench/results
```

`tasks.yaml` has ten tasks. Two are `ready` (Malayalam factual QA, Manglish
code-switch); eight are `todo` because the data does not exist yet. Tasks without
data are reported as **not run** — the harness never fills the gap with a number.

`script_purity` is the metric that matters for code-switch work: an English answer
can score decently on chrF by sharing characters, and script purity catches it
(0.00 on the "bad" fixture, 1.00 on the good one).

Adding a task: drop `tasks/<id>.jsonl` with `{"id","prompt","reference"}`, add an
entry to `tasks.yaml` with `status: ready` and its metrics, and score.

## Stage 5 — generate and score, end to end

The harness scores predictions; `eval/generate.py` produces them. Between the two
you have a full evaluation run against any OpenAI-compatible server (vLLM, Ollama,
llama.cpp, a hosted API).

```bash
# 1. answers from the checkpoint you are testing
python3 eval/generate.py --endpoint http://127.0.0.1:8000/v1 --model KeraLLM-Nano

# 2. scores for those answers
python3 benchmarks/kerabench/run_bench.py --predictions eval/predictions/KeraLLM-Nano

# 3. held-out perplexity
python3 eval/perplexity.py --backend api --endpoint http://127.0.0.1:8000/v1 \
    --model KeraLLM-Nano --file datasets/build/valid.jsonl
```

or `make generate && make eval && make ppl`.

What the runner guarantees, because a benchmark number is only worth the process
behind it:

- **resumable** — re-running skips ids already written, so a dropped connection costs one item
- **failures are recorded, not scored** — a failed call writes `{"error": ...}` with no
  prediction, and the summary counts it separately from a wrong answer
- **latency and token usage** ride along with every prediction
- **`--dry-run`** prints the plan without sending anything

`eval/test_offline.py` runs the whole loop against a fake upstream and asserts the
arithmetic: exact match of 1/5 must be 0.2, and a server returning p=0.5 logprobs
must yield perplexity 2.0. If those two numbers drift, the harness is broken.

Perplexity note: the API backend needs a server that supports `echo=true` with
`logprobs` (vLLM does; some servers do not). When it does not, the script says so
and points you at `--backend hf`, rather than reporting a number it cannot compute.

## How this fits the browser app

The app (`kerallm-app`, delivered separately) expects MLC-compiled weights. The
Nano tier is sized for exactly that: 0.6B, quantised to q4f16, ~335 MB download,
~1.4 GB VRAM, 4K context. The pipeline here produces the checkpoint; the export
step (MLC / GGUF / AWQ) belongs to the app's build, and the model ids it looks for
live in its `HUB` table — change them there when a KeraLLM checkpoint replaces the
Qwen base.

## 90-day roadmap, mapped to this repo

| Days | Stage | What you run |
|---|---|---|
| 1–15 | dataset engineering | `make data` → `make validate`, registry verification, Manglish pairs |
| 16–25 | tokenizer + baseline | `make tokenizer`, `make tokenizer-expand`, baseline KeraBench scores |
| 26–45 | continued pretraining | `make plan-cpt` → `--run` on the Nano tier |
| 46–60 | instruction tuning | build SFT data → `make plan-sft` → `--run` |
| 61–70 | alignment and safety | preference data, `ml_safety` task populated |
| 71–80 | quantise + browser | MLC export, app integration, `browser` task measured |
| 81–90 | benchmark + release | full KeraBench run, model card with real numbers |

## Verify before you publish

Everything below came from the brief and is **unverified here**. Each one changes a
number in a proposal or a licence obligation, so confirm it at the source first.

| Claim | Check it against |
|---|---|
| ₹1 crore government allocation for a Malayalam model | the official announcement / sanction order |
| Malayalam as sole official language since March 2026 | the state gazette |
| ₹65/hour IndiaAI GPU rate and eligibility | the IndiaAI compute portal, in writing |
| Sarvam-105B being Apache 2.0 and 105B | the model card on Hugging Face |
| BharatGen Param2 17B MoE, 22 languages | the model card / BharatGen release |
| MalayaLLM 7B and Ammini architectures | their model cards and papers |
| Every dataset's size and licence | each dataset card, `verified: true` in the registry |

## Limits, stated plainly

- The pipeline is single-process. It handles a few hundred MB comfortably; for
  multi-GB corpora, swap the dedupe stage for `datasets`+`datasketch` or Spark and
  keep the same manifest format.
- The Manglish transliterator is augmentation-grade, not publication-grade.
- Training scripts are thin launchers around HF Trainer / TRL. They are structured
  and syntax-checked, but this repo has never run a real training step — the first
  one is yours to run, and the plan output is what you check before you start it.
- Two tasks in KeraBench are ready. The rest are a specification, and a benchmark
  with eight empty slots is a to-do list, not a scoreboard.
- The eval runner has only ever been tested against a fake upstream. Its request
  shape matches the OpenAI schema and vLLM's echo behaviour, but the first real run
  against your server is the actual test — start with `--limit 2 --dry-run` off.
