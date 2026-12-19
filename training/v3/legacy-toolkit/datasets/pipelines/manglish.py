"""Manglish (Romanised Malayalam) -> Malayalam script, for code-switch training data.

Malayali users type Malayalam in Latin letters constantly ("njan innu varam",
"entha und", "sheriyanu"). Models trained only on clean script output look
broken in that register, so the corpus needs both directions.

This is a *rule-based transliterator with a word lexicon*, not a translator.
It gets the common function words right and mangles rare ones — which is fine
for augmentation (the model learns the mapping from many examples) but not for
publishing transliterated text. Check a sample by hand before you trust it.

Usage:
    python manglish.py --text "njan innu varam"
    python manglish.py --in manglish.jsonl --out script.jsonl --report
"""

from __future__ import annotations

import argparse
import json
import re
import sys

# Longest-match-first digraph/trigraph table. Order matters: 'chh' before 'ch'.
DIGRAPHS = [
    ("chh", "ഛ"),
    ("kh", "ഖ"),
    ("gh", "ഘ"),
    ("jh", "ഝ"),
    ("th", "ത"),
    ("dh", "ധ"),
    ("ph", "ഫ"),
    ("bh", "ഭ"),
    ("ssh", "ഷ"),
    ("sh", "ശ"),
    ("ss", "സ്സ്"),
    ("zh", "ഴ"),
    ("nj", "ഞ"),
    ("ng", "ങ്ങ"),
    ("nk", "ങ്ക"),
    ("nd", "ന്ദ"),
    ("nt", "ന്ത"),
    ("mp", "മ്പ"),
    ("mb", "മ്പ"),
    ("kk", "ക്ക"),
    ("tt", "റ്റ"),
    ("pp", "പ്പ"),
    ("ll", "ള്ള"),
    ("mm", "മ്മ"),
    ("nn", "ന്ന"),
    ("rr", "റ്റ"),
    ("ch", "ച"),
    ("j", "ജ"),
    ("y", "യ"),
    ("v", "വ"),
    ("w", "വ"),
]

# vowel sign by preceding consonant; independent form at word start
VOWELS = {
    "a": ("", "അ"),
    "aa": ("ാ", "ആ"),
    "A": ("ാ", "ആ"),
    "i": ("ി", "ഇ"),
    "ee": ("ീ", "ഈ"),
    "ii": ("ീ", "ഈ"),
    "u": ("ു", "ഉ"),
    "oo": ("ൂ", "ഊ"),
    "uu": ("ൂ", "ഊ"),
    "e": ("െ", "എ"),
    "E": ("േ", "ഏ"),
    "ae": ("േ", "ഏ"),
    "ai": ("ൈ", "ഐ"),
    "o": ("ൊ", "ഒ"),
    "O": ("ോ", "ഓ"),
    "au": ("ൗ", "ഔ"),
}

CONSONANTS = {
    "k": "ക",
    "g": "ഗ",
    "c": "ക",
    "j": "ജ",
    "T": "ട",
    "D": "ഡ",
    "N": "ണ",
    "t": "ത",
    "d": "ദ",
    "n": "ന",
    "p": "പ",
    "b": "ബ",
    "m": "മ",
    "y": "യ",
    "r": "ര",
    "l": "ല",
    "L": "ള",
    "v": "വ",
    "s": "സ",
    "h": "ഹ",
    "f": "ഫ",
    "z": "സ",
    "x": "ക്സ്",
    "q": "ക",
}

# The words that actually appear in chat. Lexicon beats rules for these.
LEXICON = {
    "njan": "ഞാൻ",
    "njaan": "ഞാൻ",
    "ente": "എന്റെ",
    "entey": "എന്റെ",
    "nee": "നീ",
    "ningal": "നിങ്ങൾ",
    "avan": "അവൻ",
    "aval": "അവൾ",
    "avar": "അവർ",
    "athu": "അത്",
    "ithu": "ഇത്",
    "ella": "എല്ലാ",
    "und": "ഉണ്ട്",
    "illa": "ഇല്ല",
    "alla": "അല്ല",
    "aanu": "ആണ്",
    "anu": "ആണ്",
    "aano": "ആണോ",
    "entha": "എന്താ",
    "enth": "എന്ത്",
    "engane": "എങ്ങനെ",
    "evide": "എവിടെ",
    "eppol": "എപ്പോൾ",
    "innu": "ഇന്ന്",
    "innale": "ഇന്നലെ",
    "naale": "നാളെ",
    "varam": "വരാം",
    "pokam": "പോകാം",
    "cheyyam": "ചെയ്യാം",
    "sheri": "ശരി",
    "sheriyanu": "ശരിയാണ്",
    "ok": "ഓക്കേ",
    "nandi": "നന്ദി",
    "veedu": "വീട്",
    "vittu": "വീട്ടിൽ",
    "kerala": "കേരളം",
    "malayalam": "മലയാളം",
    "vellam": "വെള്ളം",
    "chaya": "ചായ",
    "kaapi": "കാപ്പി",
    "paisa": "പൈസ",
    "first": "ഫസ്റ്റ്",
    "class": "ക്ലാസ്",
    "school": "സ്കൂൾ",
    "college": "കോളേജ്",
    "office": "ഓഫീസ്",
    "bus": "ബസ്",
    "train": "ട്രെയിൻ",
    "phone": "ഫോൺ",
    "net": "നെറ്റ്",
    "nallathu": "നല്ലത്",
    "nalla": "നല്ല",
    "valare": "വളരെ",
    "kurachu": "കുറച്ച്",
    "vendi": "വേണ്ടി",
    "venam": "വേണം",
    "tharamo": "തരാമോ",
    "parayu": "പറയൂ",
    "parayam": "പറയാം",
    "manasilayi": "മനസ്സിലായി",
    "manasilayilla": "മനസ്സിലായില്ല",
    "keralathil": "കേരളത്തിൽ",
    "keralam": "കേരളം",
    "malayalathil": "മലയാളത്തിൽ",
    "veetil": "വീട്ടിൽ",
    "veetile": "വീട്ടിലെ",
    "mazha": "മഴ",
    "peyyunnu": "പെയ്യുന്നു",
    "vishesham": "വിശേഷം",
    "sukhamaanu": "സുഖമാണ്",
    "sugham": "സുഖം",
    "entha vishesham": "എന്താ വിശേഷം",
    "nattil": "നാട്ടിൽ",
    "nadu": "നാട്",
    "oru": "ഒരു",
    "chila": "ചില",
    "ellam": "എല്ലാം",
    "koode": "കൂടെ",
    "koodi": "കൂടി",
    "pinne": "പിന്നെ",
    "ippol": "ഇപ്പോൾ",
    "kazhinju": "കഴിഞ്ഞു",
    "thudangi": "തുടങ്ങി",
    "theerum": "തീരും",
}

WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def _transliterate_word(word: str) -> str:
    lower = word.lower()
    if lower in LEXICON:
        return LEXICON[lower]

    out: list[str] = []
    i = 0
    n = len(lower)
    while i < n:
        # consonant digraphs first
        for src, dst in DIGRAPHS:
            if lower.startswith(src, i):
                out.append(dst)
                i += len(src)
                # a digraph is a consonant: attach a following vowel sign
                vowel, used = _take_vowel(lower, i)
                if vowel is not None:
                    out.append(vowel)
                    i += used
                else:
                    out.append("\u0d4d")  # virama
                break
        else:
            ch = lower[i]
            if ch in CONSONANTS:
                out.append(CONSONANTS[ch])
                i += 1
                vowel, used = _take_vowel(lower, i)
                if vowel is not None:
                    out.append(vowel)
                    i += used
                else:
                    out.append("\u0d4d")
            elif ch in VOWELS:
                out.append(VOWELS[ch][1])
                i += 1
            else:
                out.append(ch)
                i += 1

    text = "".join(out)
    # word-final m is the anusvara, not a consonant + virama ("vishesham" -> വിശേഷം)
    if len(text) >= 2 and text.endswith("\u0d2e\u0d4d"):
        text = text[:-2] + "\u0d02"
    # a word never ends on a bare virama: that final consonant is a chillu
    elif len(text) >= 3 and text.endswith("\u0d4d"):
        text = text[:-2] + _chillu_for(text[-2])
    return text


def _take_vowel(word: str, i: int) -> tuple[str | None, int]:
    for src in ("ai", "au", "aa", "ee", "ii", "oo", "uu", "ae"):
        if word.startswith(src, i):
            return VOWELS[src][0], len(src)
    if i < len(word) and word[i] in VOWELS:
        return VOWELS[word[i]][0], 1
    return None, 0


CHILLU_MAP = {"ന": "ൻ", "ര": "ർ", "ല": "ൽ", "ള": "ൾ", "ണ": "ൺ", "ക": "ൿ"}


def _chillu_for(consonant: str) -> str:
    return CHILLU_MAP.get(consonant, consonant + "\u0d4d")


def transliterate(text: str, keep_non_latin: bool = True) -> str:
    """Romanised Malayalam -> Malayalam script. Latin words in the lexicon map; others are converted letter by letter."""

    def repl(match: re.Match) -> str:
        return _transliterate_word(match.group(0))

    return WORD_RE.sub(repl, text)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Transliterate Manglish to Malayalam script.")
    ap.add_argument("--text")
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out", dest="out")
    ap.add_argument("--field", default="text")
    ap.add_argument("--report", action="store_true", help="print lexicon hit rate")
    args = ap.parse_args(argv)

    if args.text is not None:
        print(transliterate(args.text))
        return 0
    if not (args.inp and args.out):
        ap.error("use --text, or --in with --out")

    hits = misses = 0
    with open(args.inp, encoding="utf-8") as src, open(args.out, "w", encoding="utf-8") as dst:
        for line in src:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            text = rec.get(args.field, "")
            for w in WORD_RE.findall(text):
                if w.lower() in LEXICON:
                    hits += 1
                else:
                    misses += 1
            rec[args.field] = transliterate(text)
            dst.write(json.dumps(rec, ensure_ascii=False) + "\n")

    if args.report:
        total = hits + misses
        print(
            f"lexicon hit rate: {hits}/{total} ({hits / max(total, 1):.1%}) — "
            f"the rest went through the letter rules and needs review",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
