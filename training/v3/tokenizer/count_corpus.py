"""Count whole-document versus independently encoded word tokens without exporting text."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import pyarrow.parquet as pq
from tokenizers import Tokenizer


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def count(parquet, tokenizer_path):
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    stats = dict(documents=0, characters=0, whitespace_words=0,
                 document_tokens=0, independent_word_tokens=0)
    for batch in pq.ParquetFile(parquet).iter_batches(batch_size=32, columns=["text"]):
        texts = batch.column(0).to_pylist()
        if any(not isinstance(text, str) for text in texts):
            raise ValueError("The text column must contain non-null strings")
        stats["documents"] += len(texts)
        stats["characters"] += sum(map(len, texts))
        stats["document_tokens"] += sum(
            len(encoded.ids) for encoded in tokenizer.encode_batch(texts, add_special_tokens=False)
        )
        for text in texts:
            words = text.split()
            stats["whitespace_words"] += len(words)
            for offset in range(0, len(words), 4096):
                stats["independent_word_tokens"] += sum(
                    len(encoded.ids)
                    for encoded in tokenizer.encode_batch(words[offset:offset + 4096], add_special_tokens=False)
                )
    return {
        **stats,
        "corpus_sha256": digest(parquet),
        "tokenizer_sha256": digest(tokenizer_path),
        "vocab_size": tokenizer.get_vocab_size(),
        "tokenizers_version": importlib.metadata.version("tokenizers"),
        "pyarrow_version": importlib.metadata.version("pyarrow"),
        "method": "Encode each document as stored; separately encode each Python whitespace-split word. No special tokens.",
        "limitation": "Not the tokenizer of Qwen3. CPT packing, separators, deduplication and validation splits change totals.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() in {args.parquet.resolve(), args.tokenizer.resolve()}:
        parser.error("Output must not overwrite input")
    args.output.write_text(json.dumps(count(args.parquet, args.tokenizer), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
