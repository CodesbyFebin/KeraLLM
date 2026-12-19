"""Malayalam text normalisation shared by every stage of the pipeline.

One canonical form, applied identically to corpus text, evaluation gold answers
and model output post-processing. Everything downstream (filters, dedupe,
tokenizer mining, eval scoring) assumes this has run.

Rules, in order:
  1. Unicode NFC
  2. chillu sequences (base + virama + ZWJ) folded to the atomic chillu char
  3. zero-width characters removed
  4. Malayalam digits mapped to ASCII (configurable)
  5. quotes, dashes, ellipses and dandas folded to plain ASCII
  6. control characters and soft hyphens removed
  7. URLs / e-mails optionally dropped
  8. whitespace collapsed, lines stripped

Usage:
    python normalize.py --in raw.jsonl --out clean.jsonl --field text
    python normalize.py --text "അവന്‍ വന്നു"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass

# ---------------------------------------------------------------- constants --
ML_DIGITS = "൦൧൨൩൪൫൬൭൮൯"

# base + virama (്) + ZWJ  ->  atomic chillu
CHILLU_FOLD = {
    "ണ്\u200d": "ൺ",
    "ന്\u200d": "ൻ",
    "ര്\u200d": "ർ",
    "ല്\u200d": "ൽ",
    "ള്\u200d": "ൾ",
    "ക്\u200d": "ൿ",
}

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff\u2060"), None)

# typographic punctuation -> ASCII (keeps tokenizers from inventing new pieces)
PUNCT_FOLD = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u00ab": '"',
    "\u00bb": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2012": "-",
    "\u2212": "-",
    "\u2026": "...",
    "\u0964": ".",
    "\u0965": ".",  # devanagari danda / double danda
    "\u00a0": " ",
    "\u2007": " ",
    "\u202f": " ",
    "\u00ad": "",  # soft hyphen
    "\u0d4d\u0d4d": "\u0d4d",  # double virama typo
}

URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]{2,}\b")
CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SPACE_RE = re.compile(r"[ \t]+")
BLANKLINES_RE = re.compile(r"\n{3,}")

MALAYALAM_RANGE = (0x0D00, 0x0D7F)


@dataclass
class NormalizeConfig:
    digits_to_ascii: bool = True
    drop_urls: bool = True
    drop_emails: bool = True
    fold_punctuation: bool = True
    keep_newlines: bool = False  # False: text becomes a single line
    strip_zero_width: bool = True

    def fingerprint(self) -> str:
        import hashlib

        blob = json.dumps(self.__dict__, sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()[:12]


def fold_chillu(text: str) -> str:
    for bad, good in CHILLU_FOLD.items():
        text = text.replace(bad, good)
    return text


def normalize(text: str, cfg: NormalizeConfig | None = None) -> str:
    """Return the canonical form of ``text``."""
    cfg = cfg or NormalizeConfig()
    if not text:
        return ""

    text = unicodedata.normalize("NFC", text)
    text = fold_chillu(text)
    if cfg.strip_zero_width:
        text = text.translate(ZERO_WIDTH)

    if cfg.digits_to_ascii:
        text = text.translate(str.maketrans(ML_DIGITS, "0123456789"))

    if cfg.drop_urls:
        text = URL_RE.sub(" ", text)
    if cfg.drop_emails:
        text = EMAIL_RE.sub(" ", text)

    if cfg.fold_punctuation:
        for bad, good in PUNCT_FOLD.items():
            if bad in text:
                text = text.replace(bad, good)

    text = CTRL_RE.sub("", text)
    text = SPACE_RE.sub(" ", text)

    if cfg.keep_newlines:
        text = "\n".join(line.strip() for line in text.split("\n"))
        text = BLANKLINES_RE.sub("\n\n", text).strip()
    else:
        text = " ".join(text.split())
    return text


# ------------------------------------------------------------------ helpers --
def script_ratio(text: str) -> tuple[float, float, float]:
    """Return (malayalam, latin, other) character shares, ignoring spaces/punct."""
    ml = latin = other = 0
    for ch in text:
        if ch.isspace() or unicodedata.category(ch).startswith("P"):
            continue
        cp = ord(ch)
        if MALAYALAM_RANGE[0] <= cp <= MALAYALAM_RANGE[1]:
            ml += 1
        elif ch.isascii() and ch.isalpha():
            latin += 1
        else:
            other += 1
    total = ml + latin + other
    if not total:
        return 0.0, 0.0, 0.0
    return ml / total, latin / total, other / total


def has_malayalam(text: str) -> bool:
    return any(MALAYALAM_RANGE[0] <= ord(ch) <= MALAYALAM_RANGE[1] for ch in text)


def iter_jsonl(path: str):
    with open(path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield lineno, json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{lineno}: invalid JSON ({exc})") from exc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Normalise Malayalam text.")
    ap.add_argument("--in", dest="inp", help="input .jsonl")
    ap.add_argument("--out", dest="out", help="output .jsonl")
    ap.add_argument("--field", default="text", help="text field name (default: text)")
    ap.add_argument("--text", help="normalise a single string and print it")
    ap.add_argument("--keep-newlines", action="store_true")
    ap.add_argument("--keep-urls", action="store_true")
    args = ap.parse_args(argv)

    cfg = NormalizeConfig(keep_newlines=args.keep_newlines, drop_urls=not args.keep_urls)

    if args.text is not None:
        print(normalize(args.text, cfg))
        return 0

    if not args.inp or not args.out:
        ap.error("--in and --out are required (or use --text)")

    n = 0
    changed = 0
    with open(args.out, "w", encoding="utf-8") as fh:
        for _, rec in iter_jsonl(args.inp):
            original = rec.get(args.field, "")
            clean = normalize(original, cfg)
            if clean != original:
                changed += 1
            rec[args.field] = clean
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    print(f"normalised {n} records ({changed} changed) -> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
