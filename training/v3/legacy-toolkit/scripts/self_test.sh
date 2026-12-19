#!/usr/bin/env bash
# Real offline tests from the integrated workspace. No private/raw corpus is shipped.
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 datasets/validation/validate_fixtures.py
python3 test_tokenizer.py
python3 test_corpus.py
python3 benchmarks/kerabench/harness/eval.py --offline benchmarks/kerabench/results/example_predictions.jsonl
