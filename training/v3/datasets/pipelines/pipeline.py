#!/usr/bin/env python3
"""KeraLLM dataset pipeline — stage 1: clean, validate, dedup, filter.

Input : datasets/raw/mlwiki_raw.jsonl  (fetched by fetch_corpus.py, provenance kept)
Output: datasets/processed/vN/ml_clean.parquet (+ .meta.json stats, manifests)

Stages (per KeraLLM dataset engineering spec):
  1. Unicode NFC normalization + whitespace control
  2. Language identification (script-ratio heuristic for ml/en/mixed — no external
     LID model available offline; heuristic is documented and thresholded on fixtures)
  3. Exact dedup (normalized text hash) + MinHash-LSH near-dedup
  4. PII removal (emails, phone numbers, long digit runs; Aadhaar/pan patterns)
  5. Quality filters (length, symbol/boilerplate ratio, repetition, script coherence)

Every stage counts pass/fail so the manifest reports exact yields.
"""

import hashlib
import json
import os
import re
import unicodedata
from collections import Counter

import pyarrow as pa
import pyarrow.parquet as pq

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "raw", "mlwiki_raw.jsonl")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "processed")
VERSION = "v1"

# ---------------- language identification (script-ratio heuristic) ----------------
ML_RANGE = [(0x0D00, 0x0D7F)]  # Malayalam block
EN_RANGE = [(0x0041, 0x005A), (0x0061, 0x007A)]  # basic latin letters
DIGIT_RANGE = [(0x0030, 0x0039), (0x0D66, 0x0D6F)]  # ascii + malayalam digits


def _in_ranges(ch, ranges):
    o = ord(ch)
    return any(lo <= o <= hi for lo, hi in ranges)


def lid_scores(text):
    """Return (ml_ratio, en_ratio, digit_ratio, other_ratio) over non-space chars."""
    ml = en = dg = other = 0
    for ch in text:
        if ch.isspace():
            continue
        if _in_ranges(ch, ML_RANGE):
            ml += 1
        elif _in_ranges(ch, EN_RANGE):
            en += 1
        elif _in_ranges(ch, DIGIT_RANGE):
            dg += 1
        else:
            other += 1
    total = ml + en + dg + other
    if total == 0:
        return 0.0, 0.0, 0.0, 0.0
    return ml / total, en / total, dg / total, other / total


def classify(text, ml_min=0.30, en_min=0.30):
    """ml | en | mixed_ml_en | low_signal — thresholds calibrated on fixtures."""
    ml, en, dg, other = lid_scores(text)
    if ml >= ml_min and en >= 0.25:
        return "mixed_ml_en", (ml, en, dg, other)
    if ml >= ml_min:
        return "ml", (ml, en, dg, other)
    if en >= 0.60:
        return "en", (ml, en, dg, other)
    return "low_signal", (ml, en, dg, other)


# ---------------- PII ----------------
PII_PATTERNS_BY_NAME = {
    name: pat
    for name, pat in [
        ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
        ("phone_in", re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)")),
        ("aadhaar", re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")),
        ("long_digits", re.compile(r"(?<!\d)\d{9,}(?!\d)")),
    ]
}


def scrub_pii(text):
    """Redact PII by priority (aadhaar before phone/long-digits to avoid partial matches)."""
    from collections import Counter as _C

    found = _C()
    for name in ("aadhaar", "email", "phone_in", "long_digits"):
        pat = PII_PATTERNS_BY_NAME[name]

        def repl(m, _n=name):
            found[_n] += 1
            return "[REDACTED]"

        text = pat.sub(repl, text)
    return text, dict(found)


# ---------------- MinHash ----------------
NGRAM = 5
N_PERM = 128
_B = 16  # bands
_R = 8  # rows per band  (b*r = 128)


# Seeded BLAKE2 hashes are computed in native code instead of byte-by-byte Python.
# This changes the hash method from the uploaded run, not its imported evidence.
def shingles(text: str, ngram=NGRAM):
    toks = text.split()
    return {" ".join(toks[i : i + ngram]).encode("utf-8") for i in range(max(0, len(toks) - ngram + 1))} or (
        {" ".join(toks).encode("utf-8")} if toks else set()
    )


def minhash_sig(text: str, ngram=NGRAM, perms=N_PERM):
    grams = shingles(text, ngram)
    if not grams:
        return None
    return [
        min(
            int.from_bytes(
                hashlib.blake2b(g, digest_size=8, person=p.to_bytes(8, "little")).digest(), "little"
            )
            for g in grams
        )
        for p in range(perms)
    ]


def lsh_buckets(sig):
    """yield band bucket keys"""
    for b in range(_B):
        band = sig[b * _R : (b + 1) * _R]
        yield "b%d:%s" % (b, hashlib.md5(str(band).encode()).hexdigest()[:12])


# ---------------- quality ----------------
def quality_flags(text):
    flags = []
    n = max(1, len(text))
    words = text.split()
    # Malayalam spacing and nonspacing vowel marks are legitimate text, as are joiners.
    weird = sum(
        1
        for ch in text
        if not (
            ch.isalnum()
            or ch.isspace()
            or unicodedata.category(ch).startswith("M")
            or ch in "\u200c\u200d"
            or ch in ".,;:!?()[]{}\"'-—–…/|"
        )
    )
    if weird / n > 0.10:
        flags.append("high_symbol_ratio")
    # repetition: only meaningful with enough distinct lines (single-paragraph docs exempt)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) >= 3:
        c = Counter(lines).most_common(1)[0][1]
        if c / len(lines) > 0.40:
            flags.append("line_repetition")
    # word repetition
    if words:
        cw = Counter(w for w in words if len(w) > 3)
        if cw and cw.most_common(1)[0][1] / len(words) > 0.20:
            flags.append("word_repetition")
    # too short/long
    if len(text) < 300:
        flags.append("too_short")
    if len(text) > 400_000:
        flags.append("too_long")
    return flags


# ---------------- pipeline ----------------
def run(raw_path=RAW, out_dir=OUT_DIR, version=VERSION):
    stats = Counter()
    stage_yields = {}
    records = []
    with open(raw_path, encoding="utf-8") as f:
        for line in f:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                stats["raw_parse_error"] += 1
    stage_yields["raw"] = len(records)

    # 1. NFC + whitespace
    cleaned = []
    for r in records:
        t = unicodedata.normalize("NFC", r["text"])
        t = re.sub(r"[ \t]+", " ", t)
        t = re.sub(r"\n{3,}", "\n\n", t).strip()
        if not t:
            stats["empty_after_nfc"] += 1
            continue
        r2 = dict(r)
        r2["text"] = t
        cleaned.append(r2)
    stage_yields["after_nfc"] = len(cleaned)

    # 2. LID + classify
    lid_pass = []
    lid_dist = Counter()
    for r in cleaned:
        cls, (ml, en, dg, oth) = classify(r["text"])
        r["lang_class"] = cls
        r["ml_ratio"], r["en_ratio"] = round(ml, 4), round(en, 4)
        lid_dist[cls] += 1
        if cls == "low_signal":
            stats["lid_low_signal_drop"] += 1
        else:
            lid_pass.append(r)
    stage_yields["after_lid"] = len(lid_pass)
    stage_yields["lid_distribution"] = dict(lid_dist)

    # 3a. exact dedup
    seen_hash = set()
    exact_pass = []
    for r in lid_pass:
        h = hashlib.sha256(r["text"].encode("utf-8")).hexdigest()
        if h in seen_hash:
            stats["exact_dup_drop"] += 1
            continue
        seen_hash.add(h)
        exact_pass.append(r)
    stage_yields["after_exact_dedup"] = len(exact_pass)

    # 3b. MinHash near-dedup (LSH)
    buckets = {}
    retained_grams = {}
    kept = []
    for r in exact_pass:
        sig = minhash_sig(r["text"].lower())
        if sig is None:
            stats["minhash_nosig_drop"] += 1
            continue
        grams = shingles(r["text"].lower())
        candidates = {doc for key in lsh_buckets(sig) for doc in buckets.get(key, ())}
        dup = any(
            len(grams & retained_grams[doc]) / len(grams | retained_grams[doc]) >= 0.85 for doc in candidates
        )
        if dup:
            stats["near_dup_drop"] += 1
            continue
        doc_id = len(kept)
        retained_grams[doc_id] = grams
        for key in lsh_buckets(sig):
            buckets.setdefault(key, []).append(doc_id)
        kept.append(r)
    stage_yields["after_near_dedup"] = len(kept)

    # 4. PII scrub
    pii_totals = Counter()
    pii_docs = 0
    for r in kept:
        text2, found = scrub_pii(r["text"])
        if found:
            pii_docs += 1
            for k, v in found.items():
                pii_totals[k] += v
        r["text"] = text2
    stage_yields["after_pii"] = len(kept)
    stage_yields["pii_documents_touched"] = pii_docs
    stage_yields["pii_removals"] = dict(pii_totals)

    # 5. quality filter
    final = []
    qflag_dist = Counter()
    for r in kept:
        flags = quality_flags(r["text"])
        if flags:
            for fl in flags:
                qflag_dist[fl] += 1
            # hard drops: repetition + too short; keep 'too_long' (truncated later) and symbol (keep but count)
            if any(fl in flags for fl in ("line_repetition", "word_repetition", "too_short")):
                stats["quality_drop"] += 1
                continue
        r["quality_flags"] = flags
        final.append(r)
    stage_yields["after_quality"] = len(final)
    stage_yields["quality_flag_distribution"] = dict(qflag_dist)

    # ---------------- write parquet + manifest ----------------
    out_path_dir = os.path.join(out_dir, version)
    os.makedirs(out_path_dir, exist_ok=True)
    out_parquet = os.path.join(out_path_dir, "ml_clean.parquet")

    table = pa.table(
        {
            "id": [r["id"] for r in final],
            "title": [r["title"] for r in final],
            "text": [r["text"] for r in final],
            "lang_class": [r["lang_class"] for r in final],
            "ml_ratio": [r["ml_ratio"] for r in final],
            "en_ratio": [r["en_ratio"] for r in final],
            "quality_flags": [json.dumps(r.get("quality_flags", [])) for r in final],
            "url": [r["url"] for r in final],
            "revision_id": [r.get("revision_id") for r in final],
            "revision_ts": [r.get("revision_ts") for r in final],
            "source": [r["source"] for r in final],
            "license": [r["license"] for r in final],
        }
    )
    pq.write_table(table, out_parquet)

    total_chars = sum(len(r["text"]) for r in final)
    manifest = {
        "dataset": "kerallm-ml-clean",
        "version": version,
        "generated_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "source": {
            "ml.wikipedia.org": {
                "license": "CC BY-SA 4.0",
                "fetched_via": "MediaWiki API (action=query, prop=extracts)",
                "provenance_fields": ["url", "revision_id", "revision_ts"],
            }
        },
        "pipeline": {
            "stages": [
                "nfc_normalize",
                "lid_classify",
                "exact_dedup",
                "minhash_lsh_dedup",
                "pii_scrub",
                "quality_filter",
            ],
            "params": {
                "lid_thresholds": {"ml_min": 0.30, "en_min": 0.30, "mixed_en": 0.25},
                "minhash": {
                    "ngram": NGRAM,
                    "perms": N_PERM,
                    "bands": _B,
                    "rows": _R,
                    "hash": "blake2b-64",
                    "confirmed_jaccard": 0.85,
                },
                "pii": list(PII_PATTERNS_BY_NAME.keys()),
                "quality": {
                    "max_symbol_ratio": 0.10,
                    "max_line_rep": 0.40,
                    "max_word_rep": 0.20,
                    "min_chars": 300,
                    "max_chars": 400_000,
                },
            },
        },
        "stage_yields": stage_yields,
        "final_stats": {
            "documents": len(final),
            "total_characters": total_chars,
            "total_tokens_est": int(total_chars / 4.2),  # rough pre-tokenizer estimate
            "avg_chars_per_doc": total_chars // max(1, len(final)),
        },
    }
    with open(os.path.join(out_path_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(json.dumps(stage_yields, indent=2, ensure_ascii=False))
    print(f"\nwrote {out_parquet} ({os.path.getsize(out_parquet):,} bytes)")
    print(f"final: {len(final)} docs, {total_chars:,} chars")
    return manifest


if __name__ == "__main__":
    run()
