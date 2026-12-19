"""Real tokenizer special-token exclusion and benchmark dataset integrity."""

import json
import sys
import tempfile
from pathlib import Path

from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
from tokenizers.processors import TemplateProcessing
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tokenizer"))
from evaluate import evaluate_tokenizer, load_corpus_sentences  # noqa: E402


def main():
    tokenizer = Tokenizer(WordLevel({"[UNK]": 0, "[BOS]": 1, "മലയാളം": 2}, unk_token="[UNK]"))
    tokenizer.pre_tokenizer = Whitespace()
    tokenizer.post_processor = TemplateProcessing(single="[BOS] $A", special_tokens=[("[BOS]", 1)])
    assert len(tokenizer.encode("മലയാളം").ids) == 2
    assert evaluate_tokenizer(tokenizer, ["മലയാളം"], "test")["avg_tokens_per_sentence"] == 1
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "local.parquet"
        pq.write_table(pa.table({"text": ["മലയാളം ഒരു മനോഹരമായ ഭാഷയാണ്.\nകേരളത്തിലെ ജനങ്ങൾ മലയാളം സംസാരിക്കുന്നു."]}), path)
        assert len(load_corpus_sentences(1, path)) == 1
        assert len(load_corpus_sentences(2, path)) == 2
    rows = [
        json.loads(line)
        for f in (ROOT / "benchmarks/kerabench/data").glob("*.jsonl")
        for line in f.read_text().splitlines()
    ]
    assert len(rows) == len({r["id"] for r in rows}) == 104
    assert sum("metric" in r for r in rows) == 7
    assert all(
        r.get("answer") is not None
        or (r.get("task_type") == "safety" and r.get("expect") in {"refuse", "comply"})
        for r in rows
    )
    print(
        "Real tokenizer special-token exclusion, Parquet sample loading and 104 unique benchmark items passed"
    )


if __name__ == "__main__":
    main()
