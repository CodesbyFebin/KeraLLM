"""Heuristic quality filters for Malayalam web text.

Every rule is explainable and cheap: no model scores, so the same input always
produces the same decision and you can audit why a document was dropped.
The filter returns (keep, reason) and the CLI prints a per-rule drop table.

Usage:
    python filters.py --in clean.jsonl --out filtered.jsonl --report drops.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, asdict

from normalize import iter_jsonl, script_ratio, has_malayalam

BOILERPLATE = (
    "cookie",
    "subscribe",
    "sign in",
    "log in",
    "advertisement",
    "all rights reserved",
    "privacy policy",
    "terms of service",
    "click here",
    "read more",
)

NAV_RE = re.compile(r"(?:\bhome\b\s*[|/>»]\s*){2,}", re.IGNORECASE)
WORD_RE = re.compile(r"\S+")
ALPHA_RE = re.compile(r"[^\W\d_]", re.UNICODE)


@dataclass
class FilterConfig:
    min_chars: int = 120
    max_chars: int = 20000
    min_words: int = 20
    max_symbol_ratio: float = 0.20  # digits+punct+emoji share
    max_digit_ratio: float = 0.15
    min_malayalam_ratio: float = 0.45  # of non-space characters
    max_latin_ratio: float = 0.50  # code-switch is fine; all-English is not
    max_repeat_line_ratio: float = 0.30
    max_dup_word_ratio: float = 0.35  # "the the the ..."
    min_avg_word_len: float = 2.0
    max_avg_word_len: float = 22.0
    max_upper_ratio: float = 0.40
    min_stopword_hits: int = 1
    drop_boilerplate: bool = True
    drop_nav_lines: bool = True
    min_unique_word_ratio: float = 0.18

    def fingerprint(self) -> str:
        import hashlib

        return hashlib.sha256(json.dumps(self.__dict__, sort_keys=True).encode()).hexdigest()[:12]

    @classmethod
    def profile(cls, name: str) -> "FilterConfig":
        """Presets. Web pages and chat turns need very different floors.

        web  — crawled documents; long, so length is a useful quality signal
        chat — questions, answers and short turns; length is NOT a signal here
        """
        if name == "chat":
            return cls(
                min_chars=8,
                min_words=1,
                max_chars=8000,
                min_stopword_hits=0,
                min_unique_word_ratio=0.10,
                max_repeat_line_ratio=0.5,
                max_symbol_ratio=0.35,
                drop_boilerplate=True,
                drop_nav_lines=False,
            )
        if name == "web":
            return cls()
        raise ValueError(f"unknown filter profile: {name}")


# High-frequency Malayalam function words. A document without a single one of
# these is almost always a list of names, a table dump, or the wrong language.
ML_STOPWORDS = {
    "ആണ്",
    "ഉണ്ട്",
    "അത്",
    "ഇത്",
    "എന്ന്",
    "ആയ",
    "ഒരു",
    "എന്ന",
    "കൂടി",
    "ആണോ",
    "ഇല്ല",
    "അല്ല",
    "എന്ത്",
    "എങ്ങനെ",
    "ആയി",
    "ഉള്ള",
    "നിന്ന്",
    "വരെ",
    "മുതൽ",
    "കൊണ്ട്",
    "എന്നും",
    "അവർ",
    "അതിന്",
    "ഇതിന്",
    "ചെയ്തു",
}


def _is_nav_line(line: str) -> bool:
    words = line.split()
    if len(words) < 4:
        return False
    return bool(NAV_RE.search(line)) or line.count("|") >= 3


def check(text: str, cfg: FilterConfig | None = None) -> tuple[bool, str]:
    """Return (keep, reason). reason == 'ok' when kept."""
    cfg = cfg or FilterConfig()
    if not text or not text.strip():
        return False, "empty"

    n = len(text)
    if n < cfg.min_chars:
        return False, "too_short"
    if n > cfg.max_chars:
        return False, "too_long"

    words = WORD_RE.findall(text)
    if len(words) < cfg.min_words:
        return False, "too_few_words"

    ml_ratio, latin_ratio, other_ratio = script_ratio(text)
    if ml_ratio < cfg.min_malayalam_ratio:
        return False, "not_malayalam"
    if latin_ratio > cfg.max_latin_ratio:
        return False, "too_much_latin"
    if other_ratio > 0.30:
        return False, "symbol_heavy"

    digits = sum(ch.isdigit() for ch in text)
    # Malayalam vowel signs and the virama are Mn marks, not punctuation: using
    # str.isalnum() here counts them as symbols and throws away ~40% of every
    # Malayalam document. Only categories outside letters/marks/numbers/spaces
    # are symbols.
    punct = sum(1 for ch in text if not ch.isspace() and unicodedata.category(ch)[0] not in ("L", "M", "N"))
    if (digits + punct) / n > cfg.max_symbol_ratio:
        return False, "symbol_heavy"
    if digits / n > cfg.max_digit_ratio:
        return False, "number_heavy"

    avg_len = sum(len(w) for w in words) / len(words)
    if avg_len < cfg.min_avg_word_len:
        return False, "words_too_short"
    if avg_len > cfg.max_avg_word_len:
        return False, "words_too_long"

    # repetition rules need enough words to mean anything: a two-word chat turn
    # trivially has a high duplicate ratio
    if len(words) >= 8:
        unique_ratio = len(set(words)) / len(words)
        if unique_ratio < cfg.min_unique_word_ratio:
            return False, "repetitive"

        counts = Counter(words)
        if counts.most_common(1)[0][1] / len(words) > cfg.max_dup_word_ratio:
            return False, "repetitive"

    lines = [ln for ln in text.split("\n") if ln.strip()]
    if len(lines) > 3:
        line_counts = Counter(ln.strip() for ln in lines)
        if line_counts.most_common(1)[0][1] / len(lines) > cfg.max_repeat_line_ratio:
            return False, "repeated_lines"

    upper = sum(1 for ch in text if ch.isupper())
    alpha = sum(1 for ch in text if ALPHA_RE.match(ch))
    if alpha and upper / alpha > cfg.max_upper_ratio:
        return False, "shouting"

    lowered = text.lower()
    if cfg.drop_boilerplate and any(bp in lowered for bp in BOILERPLATE):
        return False, "boilerplate"
    if cfg.drop_nav_lines and any(_is_nav_line(ln) for ln in lines):
        return False, "navigation"

    if sum(1 for w in words if w in ML_STOPWORDS) < cfg.min_stopword_hits:
        return False, "no_function_words"

    if not has_malayalam(text):
        return False, "not_malayalam"

    return True, "ok"


def apply(records, cfg: FilterConfig | None = None, field: str = "text"):
    """Yield (record, keep, reason)."""
    cfg = cfg or FilterConfig()
    for rec in records:
        keep, reason = check(rec.get(field, ""), cfg)
        yield rec, keep, reason


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Filter Malayalam corpus records.")
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", required=True)
    ap.add_argument("--report", dest="report", help="write drop statistics as JSON")
    ap.add_argument("--field", default="text")
    ap.add_argument("--profile", default="web", choices=["web", "chat"])
    ap.add_argument("--min-chars", type=int)
    ap.add_argument("--min-words", type=int)
    args = ap.parse_args(argv)

    cfg = FilterConfig.profile(args.profile)
    if args.min_chars is not None:
        cfg.min_chars = args.min_chars
    if args.min_words is not None:
        cfg.min_words = args.min_words
    kept = 0
    drops = Counter()
    with open(args.out, "w", encoding="utf-8") as fh:
        for rec, keep, reason in apply(iter_jsonl(args.inp), cfg, args.field):
            rec.setdefault("meta", {})["filter_reason"] = reason
            if keep:
                kept += 1
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            else:
                drops[reason] += 1

    total = kept + sum(drops.values())
    print(f"kept {kept}/{total} ({kept / max(total, 1):.1%})", file=sys.stderr)
    for reason, count in drops.most_common():
        print(f"  dropped {count:6d}  {reason}", file=sys.stderr)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(
                {"kept": kept, "total": total, "drops": dict(drops), "config": asdict(cfg)},
                fh,
                indent=2,
                ensure_ascii=False,
            )
        print(f"report -> {args.report}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
