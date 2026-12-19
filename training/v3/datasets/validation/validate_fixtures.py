#!/usr/bin/env python3
"""Validate the pipeline against fixtures with known ground truth.
Every fixture must pass its expected classification/PII/quality behavior."""

import json
import sys
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location("pipeline", HERE.parent / "pipelines" / "pipeline.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

fixtures = [json.loads(line) for line in open(HERE / "validation_fixtures.jsonl", encoding="utf-8")]

passed, failed = 0, []
for fx in fixtures:
    # Construct obviously artificial pattern strings at runtime; no uploaded contact values.
    text = fx["text"]
    for marker, value in {
        "[TEST_EMAIL]": "a@b.invalid",
        "[TEST_PHONE_IN]": "6" + "0" * 9,
        "[TEST_AADHAAR]": "0" * 4 + " " + "1" * 4 + " " + "2" * 4,
        "[TEST_LONG_DIGITS]": "0" * 10,
    }.items():
        text = text.replace(marker, value)
    exp = fx["expect"]
    ok = True
    notes = []
    # LID
    cls, _ = P.classify(text)
    if cls != exp["lang"]:
        ok = False
        notes.append(f"lang: got {cls}, want {exp['lang']}")
    # PII
    scrubbed, found = P.scrub_pii(text)
    for k, v in exp["pii"].items():
        if found.get(k, 0) < v:
            ok = False
            notes.append(f"pii[{k}]: got {found.get(k, 0)}, want >= {v}")
    if exp["pii"] and "[REDACTED]" not in scrubbed:
        ok = False
        notes.append("pii: [REDACTED] marker missing")
    # quality (only meaningful if the doc survives LID; low_signal docs are dropped earlier)
    if cls != "low_signal":
        flags = P.quality_flags(text)
        drops = any(f in flags for f in ("line_repetition", "word_repetition", "too_short"))
        if drops != exp["quality_drop"]:
            ok = False
            notes.append(f"quality_drop: got {drops} ({flags}), want {exp['quality_drop']}")
    if ok:
        passed += 1
        print(f"  PASS {fx['id']}")
    else:
        failed.append((fx["id"], notes))
        print(f"  FAIL {fx['id']}: {'; '.join(notes)}")

print(f"\n{passed}/{len(fixtures)} fixtures passed")
sys.exit(0 if not failed else 1)
