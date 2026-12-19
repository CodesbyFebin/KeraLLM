"""Metrics for KeraBench — pure Python, no dependencies, no invented numbers.

  exact_match     normalised string equality
  token_f1        SQuAD-style overlap F1
  chrf            character n-gram F-score, beta=2 (recall-weighted), n=1..6
  accuracy        multiple-choice accuracy (compares the chosen option)
  script_purity   share of letters in Malayalam script — catches "answered in English"
  length_ratio    prediction length / reference length — catches truncated or rambling output

chrF follows Popović (2015): per-n precision and recall over character n-grams,
F_beta with beta=2 so that recall counts double, then averaged over n. It is the
metric to trust for Malayalam generation, because it does not need a tokenizer
and it gives partial credit for the morphology a model gets right.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

MALAYALAM_RANGE = (0x0D00, 0x0D7F)
EPS = 1e-6

PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
SPACE_RE = re.compile(r"\s+")


# ------------------------------------------------------------------ helpers --
def normalise(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace — for exact match only."""
    text = unicodedata.normalize("NFC", text or "").lower()
    text = PUNCT_RE.sub(" ", text)
    return SPACE_RE.sub(" ", text).strip()


def tokens(text: str) -> list[str]:
    return normalise(text).split()


def is_malayalam_letter(ch: str) -> bool:
    return MALAYALAM_RANGE[0] <= ord(ch) <= MALAYALAM_RANGE[1] and unicodedata.category(ch)[0] == "L"


# ------------------------------------------------------------------ metrics --
def exact_match(prediction: str, reference: str) -> float:
    return 1.0 if normalise(prediction) == normalise(reference) else 0.0


def token_f1(prediction: str, reference: str) -> float:
    p, r = Counter(tokens(prediction)), Counter(tokens(reference))
    if not p or not r:
        return 0.0
    overlap = sum((p & r).values())
    if not overlap:
        return 0.0
    precision = overlap / sum(p.values())
    recall = overlap / sum(r.values())
    return 2 * precision * recall / (precision + recall)


def _char_ngrams(text: str, n: int) -> Counter:
    # no whitespace stripping: word boundaries carry meaning in Malayalam compounds
    if len(text) < n:
        return Counter()
    return Counter(text[i : i + n] for i in range(len(text) - n + 1))


def chrf(prediction: str, reference: str, beta: float = 2.0, max_n: int = 6) -> float:
    pred = normalise(prediction).replace(" ", "")
    ref = normalise(reference).replace(" ", "")
    if not pred or not ref:
        return 0.0
    scores = []
    for n in range(1, max_n + 1):
        p_grams, r_grams = _char_ngrams(pred, n), _char_ngrams(ref, n)
        if not p_grams or not r_grams:
            continue
        overlap = sum((p_grams & r_grams).values())
        precision = overlap / (sum(p_grams.values()) + EPS)
        recall = overlap / (sum(r_grams.values()) + EPS)
        if precision + recall == 0:
            scores.append(0.0)
            continue
        beta2 = beta**2
        scores.append((1 + beta2) * precision * recall / (beta2 * precision + recall))
    return sum(scores) / len(scores) if scores else 0.0


def script_purity(text: str, reference: str = None) -> float:
    """Share of letters that are Malayalam. 1.0 = pure Malayalam, 0.0 = all Latin.

    Ignores ``reference`` so it can be used both as a task metric (where the
    harness passes a reference) and directly on a single string.
    """
    letters = [ch for ch in (text or "") if unicodedata.category(ch)[0] == "L"]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if is_malayalam_letter(ch)) / len(letters)


def length_ratio(prediction: str, reference: str) -> float:
    ref_len = max(len(normalise(reference)), 1)
    return round(len(normalise(prediction)) / ref_len, 3)


def accuracy(prediction: str, reference: str) -> float:
    """Multiple choice: compare the first letter/number of each, else the full string."""

    def head(s):
        s = (s or "").strip()
        m = re.match(r"^[\(\[]?([A-Da-d1-4])[\)\].:]?", s)
        return m.group(1).upper() if m else normalise(s)[:40]

    return 1.0 if head(prediction) == head(reference) else 0.0


def bleu(prediction: str, reference: str, max_n: int = 4, smooth: float = 0.1) -> float:
    """Sentence BLEU with add-k smoothing and a brevity penalty.

    Not identical to sacrebleu: sacrebleu's default is corpus-level with its own
    smoothing and tokenisation. This one is per sentence, so it can score a single
    prediction — cross-check with sacrebleu before publishing a BLEU number.
    """
    pred = tokens(prediction)
    ref = tokens(reference)
    if not pred or not ref:
        return 0.0

    log_sum = 0.0
    for n in range(1, max_n + 1):
        p_grams = Counter(tuple(pred[i : i + n]) for i in range(len(pred) - n + 1))
        r_grams = Counter(tuple(ref[i : i + n]) for i in range(len(ref) - n + 1))
        if not p_grams:
            return 0.0
        overlap = sum((p_grams & r_grams).values())
        total = sum(p_grams.values())
        precision = (overlap + smooth) / (total + smooth)
        log_sum += math.log(precision)

    brevity = 1.0 if len(pred) >= len(ref) else math.exp(1 - len(ref) / len(pred))
    return round(brevity * math.exp(log_sum / max_n), 4)


METRICS = {
    "exact_match": exact_match,
    "token_f1": token_f1,
    "chrf": chrf,
    "bleu": bleu,
    "accuracy": accuracy,
    "script_purity": script_purity,
}


def score(prediction: str, reference: str, metric: str) -> float:
    fn = METRICS.get(metric)
    if fn is None:
        raise KeyError(f"unknown metric '{metric}' (have: {', '.join(METRICS)})")
    return round(float(fn(prediction, reference)), 4)


# ------------------------------------------------------------------- checks --
def self_check() -> list[tuple[str, bool, str]]:
    """Assertions used by the self-test; each would fail if a metric were broken."""
    out = []

    out.append(("exact_match identical", exact_match("ഓണം", "ഓണം") == 1.0, "same string"))
    out.append(("exact_match differs", exact_match("ഓണം", "ദീപാവലി") == 0.0, "different string"))
    out.append(("exact_match ignores punctuation", exact_match("ഓണം!", "ഓണം") == 1.0, "trailing punctuation"))

    f1_same = token_f1("കേരളത്തിൽ മഴ പെയ്യുന്നു", "കേരളത്തിൽ മഴ പെയ്യുന്നു")
    out.append(("token_f1 identical == 1", abs(f1_same - 1.0) < 1e-9, f"got {f1_same}"))
    f1_half = token_f1("കേരളത്തിൽ മഴ", "കേരളത്തിൽ മഴ പെയ്യുന്നു")
    out.append(("token_f1 partial < 1", 0 < f1_half < 1, f"got {f1_half:.3f}"))
    out.append(("token_f1 disjoint == 0", token_f1("ആന", "പുലി") == 0.0, "no overlap"))

    c_same = chrf("കേരളത്തിൽ മഴ പെയ്യുന്നു", "കേരളത്തിൽ മഴ പെയ്യുന്നു")
    out.append(("chrf identical == 1", abs(c_same - 1.0) < 1e-6, f"got {c_same}"))
    c_part = chrf("കേരളത്തിൽ മഴ", "കേരളത്തിൽ മഴ പെയ്യുന്നു")
    out.append(("chrf partial between 0 and 1", 0.3 < c_part < 1.0, f"got {c_part:.3f}"))
    out.append(("chrf disjoint low", chrf("ആന", "പുലി") < 0.15, f"got {chrf('ആന', 'പുലി'):.3f}"))
    out.append(
        (
            "chrf rewards word order",
            chrf("മഴ പെയ്യുന്നു", "പെയ്യുന്നു മഴ") > chrf("മഴ പെയ്യുന്നു", "ആന വരുന്നു"),
            "shared characters",
        )
    )

    out.append(("script_purity malayalam", abs(script_purity("ഓണം") - 1.0) < 1e-9, "pure ml"))
    out.append(("script_purity latin", script_purity("Onam") == 0.0, "pure latin"))
    mixed = script_purity("ഓണം festival")
    out.append(("script_purity mixed", 0.0 < mixed < 1.0, f"got {mixed:.2f}"))

    out.append(("accuracy letter match", accuracy("B", "B) 42") == 1.0, "letter vs option"))
    out.append(("accuracy wrong letter", accuracy("A", "B) 42") == 0.0, "different letters"))

    out.append(("length_ratio equal", length_ratio("ഓണം", "ഓണം") == 1.0, "same length"))

    b_same = bleu("കേരളത്തിൽ മഴ പെയ്യുന്നു", "കേരളത്തിൽ മഴ പെയ്യുന്നു")
    out.append(("bleu identical == 1", abs(b_same - 1.0) < 1e-6, f"got {b_same}"))
    b_none = bleu("ആന വരുന്നു", "പുലി പോകുന്നു")
    out.append(("bleu disjoint low", b_none < 0.2, f"got {b_none}"))
    b_short = bleu("മഴ", "കേരളത്തിൽ ഇന്ന് നല്ല മഴ പെയ്യുന്നു")
    out.append(("bleu brevity penalty applies", b_short < 0.5, f"got {b_short}"))
    return out


if __name__ == "__main__":
    failures = 0
    for name, ok, detail in self_check():
        print(f"{'PASS' if ok else 'FAIL'}  {name:34s} {detail}")
        failures += not ok
    raise SystemExit(1 if failures else 0)
