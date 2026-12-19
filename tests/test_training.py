import unittest
import tempfile
from pathlib import Path
from training.data.pipeline import clean, read_jsonl, write_jsonl


class TrainingTests(unittest.TestCase):
    def test_real_dedup_and_unicode_roundtrip(self):
        rows = list(
            clean(
                [{"text": " മലയാളം  ഭാഷ "}, {"text": "മലയാളം ഭാഷ"}, {"text": " "}, {"text": "കേരളം"}], minimum=2
            )
        )
        self.assertEqual(len(rows), 2)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "data.jsonl"
            write_jsonl(rows, path)
            self.assertEqual(list(read_jsonl(path)), rows)
        self.assertEqual(len(rows[0]["sha256"]), 64)
