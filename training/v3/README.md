# KeraLLM 3.0 training workspace

Imported two uploaded training toolkits and the browser task suite. The primary
workflow is under this directory; `legacy-toolkit/` is a supplementary source
reference with its own README and dependency versions. GPU scripts are proposed,
not executed; they must be reviewed and configured before training. Raw and
cleaned corpus bytes, and corpus-derived tokenizer vocabularies, are deliberately
not published pending provenance/privacy and share-alike review. Obtain the
original uploaded archives or regenerate artifacts locally. The registry and
manifest document the uploaded run, not a new acquisition. Example predictions
are test fixtures, never a real model leaderboard.

From training/v3:
```sh
python -m pip install -r requirements.txt
python datasets/validation/validate_fixtures.py
python datasets/pipelines/fetch_corpus.py
python datasets/pipelines/pipeline.py
python tokenizer/train_tokenizers.py
python tokenizer/tokenizer_eval.py
python benchmarks/kerabench/harness/eval.py --offline benchmarks/kerabench/results/example_predictions.jsonl
```

The two source-like legacy data fixture files are intentionally omitted from the
public repository. The validation suite constructs artificial pattern values
from marker strings at runtime; it never publishes the uploaded contact-like
values. Use your own approved data for the legacy build command. The legacy
self-test now delegates to the integrated real offline test suite.

Updated archive: see [tracker](docs/TRACKER_3.0.md), [tokenizer gate](docs/TOKENIZER_DECISION.md), and [migration plan](docs/tokenizer-migration.md). Perplexity CLI requires a locally available checkpoint; no model perplexity has been measured. Supplementary benchmark metrics are diagnostics over example predictions, not model quality.
