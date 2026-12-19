import importlib.util
import unittest
from pathlib import Path


class SpeechMetadataTest(unittest.TestCase):
    def test_schema_validation_does_not_claim_recordings(self):
        path = Path(__file__).resolve().parents[1] / "training/v3/datasets/validate_speech_metadata.py"
        spec = importlib.util.spec_from_file_location("validate_speech_metadata", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(module.validate({}))
        # Metadata-only test record, not a real corpus or consent receipt.
        data = {
            "schema_version": 1, "dataset_id": "schema-test", "version": "test", "language": "ml",
            "source": "test declaration", "license": "test declaration",
            "consent_policy": "test declaration", "withdrawal_process": "test declaration",
            "recordings": [{"recording_id": "test-1", "dialect": "test declaration",
                            "consent_receipt": "test-receipt", "environment": "test",
                            "sample_rate_hz": 16000, "duration_seconds": 1.0,
                            "sha256": "0" * 64, "quality_review": "pending"}],
        }
        self.assertEqual(module.validate(data), [])
        data["recordings"][0]["consent_receipt"] = ""
        self.assertTrue(module.validate(data))
        data["recordings"][0]["consent_receipt"] = "test-receipt"
        data["recordings"].append(data["recordings"][0])
        self.assertIn("recording 2: recording_id invalid or duplicate", module.validate(data))
