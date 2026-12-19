"""Actual Parquet scans and safetensors file round trips; no fake upstream clients."""
import json
import tempfile
from pathlib import Path

import numpy as np
import polars as pl
from safetensors.numpy import save_file
from safetensors import SafetensorError
from profile_artifacts import profile_corpus, profile_weights


def main():
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        corpus = root / "data.parquet"
        pl.DataFrame({
            "text": ["കേരളം", "കേരളം", "English", "", None],
            "source": ["reviewed", "reviewed", "reviewed", None, ""],
            "license": ["CC-BY-4.0", "CC-BY-4.0", "custom", "", None],
        }).write_parquet(corpus)
        report = profile_corpus(corpus)
        assert report["stats"] == {
            "rows": 5, "nonempty_rows": 3, "unique_nonempty_texts": 2,
            "characters": 17, "malayalam_block_characters": 10,
            "rows_with_malayalam_block": 2, "rows_missing_license": 2, "rows_missing_source": 2,
            "exact_duplicate_nonempty_rows": 1,
        }, report
        assert report["license_declarations"]["CC-BY-4.0"] == 2
        assert report["license_declarations"]["other_declared"] == 1
        assert "കേരളം" not in json.dumps(report, ensure_ascii=False)
        weights = root / "weights.safetensors"
        save_file({"matrix": np.arange(6, dtype=np.float32).reshape(2, 3),
                   "bias": np.array([1, 2], dtype=np.int64)}, str(weights))
        result = profile_weights(weights)
        assert result["tensor_count"] == 2 and result["total_elements"] == 8
        assert result["elements_by_dtype"] == {"F32": 6, "I64": 2}
        weights.write_bytes(b"not a safetensors checkpoint")
        try:
            profile_weights(weights)
        except SafetensorError:
            pass
        else:
            raise AssertionError("Invalid checkpoint accepted")
    print("PASS: real Polars Parquet profile, safetensors header inspection and invalid-file rejection")


if __name__ == "__main__":
    main()
