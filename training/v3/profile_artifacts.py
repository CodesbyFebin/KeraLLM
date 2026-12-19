"""Local, reproducible inspection of prepared corpora and safetensors checkpoints.

No Python model import, remote-code loading, pickle, training, or inference.
Only aggregate corpus statistics and tensor header information are exported.
"""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import polars as pl
import safetensors
from safetensors import safe_open


def file_digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_path(path, suffix):
    path = Path(path).expanduser().resolve(strict=True)
    if not path.is_file() or path.suffix.lower() != suffix:
        raise ValueError(f"Choose a local {suffix} file")
    return path


def profile_corpus(path):
    """Use actual Polars lazy Parquet scans; report exact counts, not a language model."""
    path = validate_path(path, ".parquet")
    digest = file_digest(path)
    frame = pl.scan_parquet(path, glob=False)
    schema = frame.collect_schema()
    required = ("text", "source", "license")
    if any(schema.get(name) != pl.String for name in required):
        raise ValueError("Expected UTF-8 text, source and license columns")
    text = pl.col("text").fill_null("")
    present = text.str.strip_chars().str.len_chars() > 0
    ml = text.str.count_matches("[\u0D00-\u0D7F]")
    chars = text.str.len_chars()
    has_license = pl.col("license").fill_null("").str.strip_chars().str.len_chars() > 0
    has_source = pl.col("source").fill_null("").str.strip_chars().str.len_chars() > 0

    stats = frame.select(
        pl.len().alias("rows"),
        present.sum().alias("nonempty_rows"),
        text.filter(present).n_unique().alias("unique_nonempty_texts"),
        chars.cast(pl.UInt64).sum().alias("characters"),
        ml.cast(pl.UInt64).sum().alias("malayalam_block_characters"),
        (ml > 0).sum().alias("rows_with_malayalam_block"),
        (~has_license).sum().alias("rows_missing_license"),
        (~has_source).sum().alias("rows_missing_source"),
    ).collect(engine="streaming").row(0, named=True)
    stats["exact_duplicate_nonempty_rows"] = stats["nonempty_rows"] - stats["unique_nonempty_texts"]
    # License values are declarations, not verified permission to train. Do not expose raw labels.
    known = ["CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-SA-3.0", "Apache-2.0", "MIT", "ODC-BY-1.0"]
    license_expr = pl.col("license").fill_null("").str.strip_chars()
    counts = frame.select(
        *[(license_expr == name).sum().alias(name) for name in known],
        (has_license & ~license_expr.is_in(known)).sum().alias("other_declared"),
    ).collect(engine="streaming").row(0, named=True)
    if file_digest(path) != digest:
        raise ValueError("Corpus changed during inspection; rerun on an immutable input")
    return {
        "kind": "kerallm-corpus-profile-v1",
        "engine": {"name": "polars", "version": pl.__version__},
        "sha256": digest,
        "bytes": path.stat().st_size,
        "stats": stats,
        "license_declarations": counts,
        "limitations": "Unicode block counts are not language identification; license declarations are not rights verification.",
    }


def profile_weights(path):
    """Inspect the actual safetensors header without allocating tensor arrays or running code."""
    path = validate_path(path, ".safetensors")
    digest = file_digest(path)
    types = Counter()
    elements = Counter()
    with safe_open(path, framework="np", device="cpu") as tensors:
        for name in tensors.keys():
            view = tensors.get_slice(name)
            dtype = view.get_dtype()
            types[dtype] += 1
            elements[dtype] += math.prod(view.get_shape())
    if file_digest(path) != digest:
        raise ValueError("Checkpoint changed during inspection")
    return {
        "kind": "kerallm-safetensors-profile-v1",
        "engine": {"name": "safetensors", "version": safetensors.__version__},
        "sha256": digest,
        "bytes": path.stat().st_size,
        "tensor_count": sum(types.values()),
        "total_elements": sum(elements.values()),
        "tensors_by_dtype": dict(sorted(types.items())),
        "elements_by_dtype": dict(sorted(elements.items())),
        "limitations": "Header and file digest only; no architecture, model quality, ownership or training claim.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["corpus", "weights"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--output", type=Path, help="Optional local JSON report path")
    args = parser.parse_args()
    result = (profile_corpus if args.kind == "corpus" else profile_weights)(args.path)
    content = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        if args.output.resolve() == args.path.resolve():
            parser.error("Report must not overwrite the inspected file")
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
