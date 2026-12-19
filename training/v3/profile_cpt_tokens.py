"""Count actual corpus tokens with an exact tokenizer artifact, without exporting text."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import pyarrow
import pyarrow.parquet as pq
from tokenizers import Tokenizer
import tokenizers


def sha256(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def profile_cpt_tokens(corpus, tokenizer_path):
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    tokenizer.no_padding()
    tokenizer.no_truncation()
    docs = chars = words = tokens = 0
    for batch in pq.ParquetFile(corpus).iter_batches(batch_size=16, columns=["text"]):
        texts = [value for value in batch.column(0).to_pylist() if isinstance(value, str) and value.strip()]
        docs += len(texts)
        chars += sum(len(value) for value in texts)
        words += sum(len(value.split()) for value in texts)
        tokens += sum(len(value.ids) for value in tokenizer.encode_batch(texts, add_special_tokens=False))
    return {
        "kind": "kerallm-cpt-token-profile-v1",
        "corpus_sha256": sha256(corpus),
        "tokenizer_sha256": sha256(tokenizer_path),
        "tokenizers_version": tokenizers.__version__,
        "pyarrow_version": pyarrow.__version__,
        "special_tokens": False,
        "documents": docs,
        "characters": chars,
        "whitespace_words": words,
        "tokens": tokens,
        "targets": [
            {"tokens": target, "coverage_percent": 100 * tokens / target,
             "corpus_multiple": target / tokens if tokens else None,
             "whole_corpus_passes": math.ceil(target / tokens) if tokens else None}
            for target in (100_000_000, 500_000_000)
        ],
        "limitations": "Token totals do not establish rights, unique training signal, or model readiness. "
                       "Repeated epochs are not new data.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("tokenizer", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    content = json.dumps(profile_cpt_tokens(args.corpus, args.tokenizer), indent=2) + "\n"
    if args.output:
        args.output.write_text(content)
    print(content, end="")


if __name__ == "__main__":
    main()
