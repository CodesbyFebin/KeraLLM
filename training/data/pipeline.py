"""Download operator-selected datasets, normalize, exact deduplicate and mix into JSONL."""

import argparse
import hashlib
import json
import random
import unicodedata
from pathlib import Path


def normalized(text):
    return unicodedata.normalize("NFC", " ".join(text.split()))


def clean(rows, minimum=20):
    seen = set()
    for row in rows:
        text = normalized(str(row.get("text", "")))
        if len(text) < minimum:
            continue
        key = hashlib.sha256(text.encode()).hexdigest()
        if key not in seen:
            seen.add(key)
            yield {"text": text, "sha256": key}


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def write_jsonl(rows, output):
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", action="append", default=[])
    p.add_argument("--dataset")
    p.add_argument("--subset")
    p.add_argument("--split", default="train")
    p.add_argument("--column", default="text")
    p.add_argument("--limit", type=int, default=10000)
    p.add_argument("--output", required=True)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    if a.limit <= 0 or not (a.input or a.dataset):
        p.error("Provide an input/dataset and positive limit")
    from itertools import chain, islice

    sources = [read_jsonl(x) for x in a.input]
    if a.dataset:
        from datasets import load_dataset

        ds = load_dataset(a.dataset, a.subset, split=a.split, streaming=True)
        sources.append(({"text": r[a.column]} for r in ds))
    rows = list(islice(clean(chain.from_iterable(sources)), a.limit))
    random.Random(a.seed).shuffle(rows)
    if not rows:
        raise ValueError("No usable records")
    write_jsonl(rows, a.output)


if __name__ == "__main__":
    main()
