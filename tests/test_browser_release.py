"""File integrity and scoring tests; authored fixture strings are not inference."""
import json
import tempfile
import unittest
from pathlib import Path

from training.browser_release.gates import CASES, compare, file_hash, lexical_report, read_cases, verify


class BrowserReleaseTests(unittest.TestCase):
    def test_empty_tampered_and_incomplete_candidate_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {"variant": "mlc-q4f16", "revision": "a" * 40, "files": {}}
            with self.assertRaises(ValueError):
                verify(root, manifest)
            f = root / "tokenizer.json"
            f.write_text("{}")
            manifest["files"] = {"tokenizer.json": file_hash(f)}
            with self.assertRaisesRegex(ValueError, "MLC config"):
                verify(root, manifest)
            f.write_text('{"changed":true}')
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                verify(root, manifest)

    def test_matching_structural_fixture_does_not_certify_release(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Minimal valid WASM module and non-model files: unit fixture only.
            inputs = {"model.wasm": b"\0asm\x01\0\0\0", "params_shard_0.bin": b"fixture",
                      "mlc-chat-config.json": json.dumps({"quantization": "q4f16_1", "context_window_size": 4096}).encode(),
                      "tensor-cache.json": b"{}", "tokenizer.json": b"{}"}
            for name, content in inputs.items():
                (root / name).write_bytes(content)
            manifest = {"variant": "mlc-q4f16", "revision": "a" * 40,
                        "files": {name: file_hash(root / name) for name in inputs}}
            result = verify(root, manifest)
            self.assertTrue(result["integrity_pass"])
            self.assertFalse(result["release_ready"])
            (root / "extra").write_text("not in manifest")
            with self.assertRaisesRegex(ValueError, "Manifest paths"):
                verify(root, manifest)

    def test_gate_scores_actual_supplied_text_and_missing_is_not_pass(self):
        cases = read_cases()
        answers = {c["id"]: " ".join(c["must_include"]) or "Authored test fixture" for c in cases}
        result = lexical_report(answers)
        self.assertEqual(result["cases"], 35)
        self.assertGreater(len(result["manual_review"]), 0)
        self.assertFalse(result["release_ready"])
        with self.assertRaises(ValueError):
            lexical_report({})
        base = {"case_sha256": file_hash(CASES), "kind": "authored_fixture", "answers": answers}
        with self.assertRaisesRegex(ValueError, "live-provider"):
            compare(base, base)
        # Test threshold math only. The label is deliberately in-memory, never a receipt.
        base["kind"] = "live_provider"
        candidate = dict(base, answers={c["id"]: "Unrelated authored text" for c in cases})
        outcome = compare(base, candidate)
        self.assertFalse(outcome["lexical_delta_pass"])
        self.assertFalse(outcome["release_ready"])
