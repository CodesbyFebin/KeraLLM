# Decisions, and why

Short records of the choices that are expensive to reverse.

## 1. Nano (0.6B) first, not 7B or 105B

A 0.6B model that genuinely improves Malayalam and runs in a browser is a product.
A 7B model that is 3 points better on a benchmark nobody has run yet is a demo.
The browser tier also forces discipline: 335 MB, 1.4 GB VRAM, 4K context — every
quality gain has to be real, because there is no headroom to hide in.

## 2. Two filter profiles, not one

Web pages and chat turns have different distributions. A single `min_chars=120`
threshold silently deletes most of a chat corpus. `--profile web|chat` makes the
choice explicit and per-source.

## 3. Splits by hash, not by sample

`assign_split()` hashes the document id with a fixed salt. Re-running the pipeline
never moves a document from train to test, so a score you reported last month is
still comparable today. Random sampling would silently invalidate every comparison.

## 4. The benchmark harness does not generate

Generation is expensive and platform-specific (GPU, quantisation, prompt template).
Scoring is deterministic. Keeping them apart means the same predictions can be
re-scored after a metric change, and a benchmark number can always be traced to a
file of predictions.

## 5. Tasks without data are reported as "not run"

Eight of the ten KeraBench tasks have no data yet. The harness prints them as not
run rather than omitting them, because an omitted task looks like a pass.

## 6. The vocabulary expansion can refuse

`expand_tokenizer.py` exits 3 when the additions do not reduce tokens/word on the
measured corpus. A vocabulary change that does not improve fertility costs you a
resize, a continued-pretrain run and an export — worth a hard stop.

## 7. No fabricated numbers anywhere

Throughput is labelled an assumption, GPU cost is left as arithmetic on a rate you
supply, and the README lists every claim from the brief that still needs verifying.
