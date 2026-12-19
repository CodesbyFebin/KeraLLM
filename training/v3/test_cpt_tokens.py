"""Actual tokenizer encoding and Parquet scan with a small authored bilingual corpus."""
import tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
from tokenizers import Tokenizer, models, trainers, pre_tokenizers
from profile_cpt_tokens import profile_cpt_tokens


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        texts = ["കേരളം മലയാളം", "മലയാളം English", "Kerala"]
        tok = Tokenizer(models.BPE(unk_token="[UNK]"))
        tok.pre_tokenizer = pre_tokenizers.Whitespace()
        tok.train_from_iterator(texts, trainers.BpeTrainer(vocab_size=100, special_tokens=["[UNK]"]))
        path = root / "tokenizer.json"
        tok.save(str(path))
        corpus = root / "corpus.parquet"
        pq.write_table(pa.table({"text": texts + ["", None]}), corpus)
        result = profile_cpt_tokens(corpus, path)
        expected = sum(len(tok.encode(text, add_special_tokens=False).ids) for text in texts)
        assert result["tokens"] == expected
        assert result["documents"] == 3 and result["characters"] == sum(map(len, texts))
        assert result["whitespace_words"] == 5
        assert result["targets"][0]["coverage_percent"] == expected * 100 / 100_000_000
        assert len(result["corpus_sha256"]) == len(result["tokenizer_sha256"]) == 64
    print("PASS: actual BPE encoding and Parquet token profile")


if __name__ == "__main__":
    main()
