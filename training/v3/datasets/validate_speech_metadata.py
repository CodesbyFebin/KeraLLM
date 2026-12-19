"""Validate metadata declarations, never infer consent, license or transcript quality."""
import argparse
import json
import math
import re
from pathlib import Path


def validate(data):
    required = {"schema_version", "dataset_id", "version", "language", "source", "license",
                "consent_policy", "withdrawal_process", "recordings"}
    if not isinstance(data, dict) or set(data) != required:
        return ["dataset fields must match schema exactly"]
    errors = []
    def token(value):
        return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9._-]{1,80}", value) is not None
    def text(value):
        return isinstance(value, str) and bool(value.strip())
    if type(data["schema_version"]) is not int or data["schema_version"] != 1 or data["language"] != "ml":
        errors.append("schema_version/language invalid")
    if not token(data["dataset_id"]):
        errors.append("dataset_id invalid")
    for field in ("version", "source", "license", "consent_policy", "withdrawal_process"):
        if not text(data[field]):
            errors.append(field + " missing")
    rows = data["recordings"]
    if not isinstance(rows, list) or not rows:
        return errors + ["recordings must be a nonempty list"]
    fields = {"recording_id", "dialect", "consent_receipt", "environment", "sample_rate_hz",
              "duration_seconds", "sha256", "quality_review"}
    seen = set()
    for i, row in enumerate(rows):
        prefix = f"recording {i + 1}: "
        if not isinstance(row, dict) or set(row) != fields:
            errors.append(prefix + "fields must match schema")
            continue
        identifier = row["recording_id"]
        if not token(identifier) or identifier in seen:
            errors.append(prefix + "recording_id invalid or duplicate")
        else:
            seen.add(identifier)
        for field in ("dialect", "environment"):
            if not text(row[field]):
                errors.append(prefix + field + " missing")
        if not token(row["consent_receipt"]):
            errors.append(prefix + "consent_receipt invalid")
        if type(row["sample_rate_hz"]) is not int or row["sample_rate_hz"] < 8000:
            errors.append(prefix + "sample rate invalid")
        duration = row["duration_seconds"]
        if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
            errors.append(prefix + "duration invalid")
        if not isinstance(row["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", row["sha256"]):
            errors.append(prefix + "digest invalid")
        if row["quality_review"] not in ("pending", "reviewed", "rejected"):
            errors.append(prefix + "quality_review invalid")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(json.loads(args.metadata.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        errors = [str(exc)]
    print(json.dumps({"schema_valid": not errors, "errors": errors,
                      "scope": "metadata validation only; rights and quality unverified"}, indent=2))
    raise SystemExit(bool(errors))
