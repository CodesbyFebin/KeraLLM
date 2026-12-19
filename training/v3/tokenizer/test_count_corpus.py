import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace

from count_corpus import count


class CountCorpusTest(unittest.TestCase):
    def test_real_tokenization_and_parquet(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            corpus = root / "corpus.parquet"
            artifact = root / "tokenizer.json"
            tokenizer = Tokenizer(WordLevel({"[UNK]": 0, "കേരളം": 1, "hello": 2}, unk_token="[UNK]"))
            tokenizer.pre_tokenizer = Whitespace()
            tokenizer.save(str(artifact))
            pq.write_table(pa.table({"text": ["കേരളം hello", "hello"]}), corpus)
            result = count(corpus, artifact)
            self.assertEqual(result["documents"], 2)
            self.assertEqual(result["whitespace_words"], 3)
            self.assertEqual(result["document_tokens"], 3)
            self.assertEqual(result["independent_word_tokens"], 3)
            self.assertEqual(len(result["corpus_sha256"]), 64)
            self.assertEqual(len(result["tokenizer_sha256"]), 64)

    def test_null_text_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            corpus = root / "corpus.parquet"
            artifact = root / "tokenizer.json"
            Tokenizer(WordLevel({"[UNK]": 0}, unk_token="[UNK]")).save(str(artifact))
            pq.write_table(pa.table({"text": ["hello", None]}), corpus)
            with self.assertRaises(ValueError):
                count(corpus, artifact)


if __name__ == "__main__":
    unittest.main()
