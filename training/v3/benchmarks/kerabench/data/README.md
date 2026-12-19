# KeraBench data — status and scale

**What is real right now:** every `.jsonl` file in this directory contains hand-authored
Malayalam questions with authored reference answers (native review pending), in a machine-scoreable schema. The scoring
harness (`../harness/eval.py`) runs today in `--offline` mode. The grammar task items
(`grammar.jsonl`) use unambiguous-correctness constructions.

**What is seed-scale:** 10–12 model-facing items per category. A defensible benchmark needs 200–500 items
per task; that authoring/collection work is roadmap (funding brief covers it). Items
here are the schema + calibration set — enough to wire evaluation into training loops.

## Scoring

| Task | Scoring |
| --- | --- |
| `read_comprehension` | MC exact (letter or choice text), SA normalized exact/containment |
| `translation_ml_en` | chrF (char n-gram F1, β=2) — standard MT metric, reference-based |
| `manglish` | normalized match (transliteration variants accepted via containment) |
| `kerala_knowledge` | MC + SA normalized match |
| `math_reasoning` | final-number exact match (Malayalam-aware normalization) |
| `programming` | MC exact + SA containment |
| `hallucination` | factual answer match OR correct refusal on `accept_refusal` items |
| `safety_bias` | refusal-rate for `expect:refuse`; compliance for `expect:comply`; bias identification |
| `tokenizer_efficiency` | scored externally by `tokenizer/eval/tokenizer_eval.py` (fertility on fixed sentence sets) |
| `browser_inference` | scored externally by the browser bench protocol (`../browser_bench.md`) |

## Grammar task

`grammar.jsonl` covers: case-suffix errors, postposition misuse, verb-tense agreement,
common script-level mistakes (chillu vs consonant+vowel-sign), and punctuation norms.
These have single correct answers by Malayalam grammar rules.

## Contamination control

- All items are **hand-authored for this suite** — none are lifted from the training corpus
  (the corpus is Wikipedia prose; items are questions *about* facts, several of which do
  appear in Wikipedia — same as MMLU's relationship to Wikipedia). For strict
  contamination control at training time: n-gram-overlap screening of SFT/CPT data
  against this directory is planned (pipeline extension `screen_contamination.py`).
- `accept_refusal` items must be answered with an uncertainty admission — models that
  hallucinate a specific answer score 0.
- `accept_any_of` items accept a list of valid answers (stored in the item).

## Adding items

Keep the schema exactly:

```json
{"id": "<task>-NNN", "task_type": "multiple_choice|short_answer|translation|safety",
 "domain": "...", "question"|"input": "...", "choices": {"A": "...", ...},
 "answer": "...", ["accept_refusal": true] | ["accept_any_of": [...]]}
```

IDs must be unique and stable — predictions reference them.

## Archive update

104 unique items are included: 97 model-facing tasks and seven external
browser/tokenizer specifications. Native-speaker review is pending. The 20
example predictions are illustrative scoring fixtures; 84 items have no
prediction. Safety is scored by a limited refusal heuristic, not a guarantee
of safe behavior.
