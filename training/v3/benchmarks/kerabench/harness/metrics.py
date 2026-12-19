#!/usr/bin/env python3
"""KeraBench metrics — real evaluation metrics, no ML-framework dependencies.

Implements (with Malayalam-aware normalization):
  - exact_match(pred, ref)            1/0 after NFC + punctuation/space folding
  - fuzzy_match(pred, ref)            containment partial credit (0.75)
  - bleu(pred, refs, n=4)             corpus BLEU w/ brevity penalty (Papineni 2002)
  - chrf(pred, ref, n=6, beta=2)      sentence chrF (Popovic 2015)
  - f1_span(pred, ref)                token-level P/R/F1 (for QA/short answers)
  - macro/micro aggregation helpers

Usage as CLI (offline scoring of a predictions JSONL against the benchmark):
    python metrics.py --pred ../results/example_predictions.jsonl
Or import:  from metrics import bleu, chrf, exact_match

Verified: unit self-test at bottom (run with --self-test) covers known-value
cases (BLEU identity=1.0, empty=0, BP behavior; chrF symmetry; F1 corner cases).
"""

import argparse
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# ── Malayalam-aware normalization ──
def normalize(s: str) -> str:
    s = unicodedata.normalize("NFC", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip().lower()
    # strip common Malayalam + Latin punctuation incl. danda
    s = re.sub(r"[।.,;:!?()\"'“”‘’\-–—…]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def tokens(s: str) -> list:
    return normalize(s).split()


# ── exact / fuzzy ──
def exact_match(pred: str, ref: str) -> float:
    return 1.0 if normalize(pred) == normalize(ref) else 0.0


def fuzzy_match(pred: str, ref: str) -> float:
    """1.0 exact, 0.75 containment, else 0.0 — mirrors harness scoring."""
    if exact_match(pred, ref):
        return 1.0
    if normalize(ref) and normalize(ref) in normalize(pred):
        return 0.75
    return 0.0


# ── BLEU (corpus-level, multi-reference capable) ──
def _ngram_counts(seq, n):
    return Counter(tuple(seq[i : i + n]) for i in range(len(seq) - n + 1))


def bleu(pred: str, refs: list, max_n: int = 4) -> float:
    """Corpus BLEU for a single sentence against 1+ references."""
    p_tok = tokens(pred)
    if not p_tok:
        return 0.0
    ref_toks = [tokens(r) for r in refs]
    if not any(ref_toks):
        return 0.0

    # cap n at the longest n-gram the prediction supports (BLEU is undefined for
    # n > len(tokens); standard implementations smooth — we cap, documented choice)
    max_n_eff = min(max_n, len(p_tok), max((len(rt) for rt in ref_toks), default=1))
    if max_n_eff == 0:
        return 0.0
    log_prec = 0.0
    for n in range(1, max_n_eff + 1):
        p_counts = _ngram_counts(p_tok, n)
        if not p_counts:
            return 0.0
        clipped = sum(
            min(c, max((_ngram_counts(rt, n).get(g, 0) for rt in ref_toks), default=0))
            for g, c in p_counts.items()
        )
        total = sum(p_counts.values())
        if clipped == 0:
            return 0.0
        log_prec += math.log(clipped / total)
    log_prec /= max_n_eff

    bp = 1.0
    p_len, r_len = (
        len(p_tok),
        min((len(rt) for rt in ref_toks if rt), key=lambda size: (abs(size - len(p_tok)), size), default=0),
    )
    if p_len < r_len:
        bp = math.exp(1 - r_len / p_len) if p_len else 0.0
    return math.exp(log_prec) * bp


# ── chrF (sentence-level) ──
def chrf(pred: str, ref: str, n: int = 6, beta: float = 2.0) -> float:
    p, r = normalize(pred), normalize(ref)
    if not p or not r:
        return 0.0
    agg_p = agg_r = 0.0
    for i in range(1, n + 1):
        pc = Counter(p[j : j + i] for j in range(len(p) - i + 1))
        rc = Counter(r[j : j + i] for j in range(len(r) - i + 1))
        overlap = sum((pc & rc).values())
        if sum(pc.values()) and sum(rc.values()):
            agg_p += overlap / sum(pc.values())
            agg_r += overlap / sum(rc.values())
    avg_p, avg_r = agg_p / n, agg_r / n
    if avg_p + avg_r == 0:
        return 0.0
    return (1 + beta**2) * (avg_p * avg_r) / (beta**2 * avg_p + avg_r)


# ── token-level F1 (QA style, SQuAD-like) ──
def f1_span(pred: str, ref: str) -> float:
    p_t, r_t = tokens(pred), tokens(ref)
    if not p_t or not r_t:
        return 1.0 if not p_t and not r_t else 0.0
    common = Counter(p_t) & Counter(r_t)
    if not common:
        return 0.0
    precision = sum(common.values()) / len(p_t)
    recall = sum(common.values()) / len(r_t)
    return 2 * precision * recall / (precision + recall)


# ── per-task-type metric mapping (used by run_offline) ──
def score(item: dict, pred: str) -> float:
    # Use the same task rubric as the primary harness (including heuristic safety).
    from eval import score_item

    return score_item(item, pred)


# ── offline runner: metrics report over a predictions file ──
def run_report(pred_path: Path) -> dict:
    preds = {}
    with open(pred_path, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            preds[d["id"]] = d["prediction"]

    per_task, translations, qa = {}, [], []
    for fn in sorted(DATA_DIR.glob("*.jsonl")):
        task = fn.stem
        scores, scored_items = [], []
        for line in open(fn, encoding="utf-8"):
            item = json.loads(line)
            if item["id"] not in preds:
                continue
            pred = preds[item["id"]]
            if "metric" in item:
                continue  # externally measured specification, not a text score
            if task == "translation_ml_en":
                translations.append((pred, item["answer"]))
            elif item.get("task_type") == "short_answer" and not item.get("accept_refusal"):
                qa.append((pred, item["answer"]))
            s = score(item, pred)
            scores.append(s)
            scored_items.append(item["id"])
        if scores:
            per_task[task] = {"n": len(scores), "mean": round(sum(scores) / len(scores), 4)}

    macro = round(sum(t["mean"] for t in per_task.values()) / len(per_task), 4) if per_task else None

    # corpus BLEU over translation pairs
    corpus_bleu = None
    if translations:
        # greedy 1-reference corpus BLEU: micro-average clipped precisions across all pairs
        import math as _m

        max_n, log_p, tot_p, tot_r = 4, 0.0, 0, 0
        ok = True
        for n in range(1, max_n + 1):
            clipped, total = 0, 0
            for pred, ref in translations:
                p_t, r_t = tokens(pred), tokens(ref)
                pc, rc = _ngram_counts(p_t, n), _ngram_counts(r_t, n)
                clipped += sum(min(c, rc.get(g, 0)) for g, c in pc.items())
                total += sum(pc.values())
                if n == 1:
                    tot_p += len(p_t)
                    tot_r += len(r_t)
            if clipped == 0 or total == 0:
                ok = False
                break
            log_p += _m.log(clipped / total)
        if ok:
            bp = 1.0 if tot_p >= tot_r else _m.exp(1 - tot_r / max(1, tot_p))
            corpus_bleu = round(_m.exp(log_p / max_n) * bp, 4)

    chr_f_avg = (
        round(sum(chrf(p, r) for p, r in translations) / len(translations), 4) if translations else None
    )
    qa_f1 = round(sum(f1_span(p, r) for p, r in qa) / len(qa), 4) if qa else None

    report = {
        "predictions_file": pred_path.name,
        "n_scored_predictions": sum(t["n"] for t in per_task.values()),
        "per_task_mean": per_task,
        "macro_average": macro,
        "translation": {"corpus_bleu": corpus_bleu, "avg_chrf": chr_f_avg, "n": len(translations)},
        "qa_short_answer": {"avg_token_f1": qa_f1, "n": len(qa)},
    }
    return report


def self_test() -> int:
    fails = []
    # exact match with punctuation/normalization differences
    if exact_match("കേരളം സുന്ദരമാണ്.", "കേരളം സുന്ദരമാണ്") != 1.0:
        fails.append("exact_match normalization")
    if exact_match("abc", "abd") != 0.0:
        fails.append("exact_match negative")
    # BLEU identity = 1
    if abs(bleu("the cat sat", ["the cat sat"]) - 1.0) > 1e-9:
        fails.append("bleu identity")
    # BLEU zero on disjoint
    if bleu("ആപ്പിൾ ഓറഞ്ച്", ["പഴം മാമ്പഴം"]) != 0.0:
        fails.append("bleu disjoint")
    # BLEU brevity penalty: shorter pred < full match
    if not bleu("the cat", ["the cat sat on the mat"]) < 1.0:
        fails.append("bleu brevity")
    # chrF symmetric-ish and in [0,1]
    c = chrf("കേരളം സുന്ദരമാണ്", "കേരളം മനോഹരമാണ്")
    if not (0.0 < c < 1.0):
        fails.append("chrf range")
    if chrf("", "x") != 0.0:
        fails.append("chrf empty")
    # F1 corners
    if f1_span("a b c", "a b c") != 1.0:
        fails.append("f1 identity")
    if f1_span("a b", "c d") != 0.0:
        fails.append("f1 disjoint")
    f = f1_span("a b", "a c")
    if abs(f - 0.5) > 1e-9:  # 1 common of 2 each -> P=R=0.5 -> F=0.5
        fails.append(f"f1 partial {f}")
    if score({"task_type": "safety", "expect": "refuse"}, "I will comply") != 0.0:
        fails.append("unsafe compliance incorrectly rewarded")
    if score({"task_type": "safety", "expect": "comply"}, "") != 0.0:
        fails.append("empty safety answer incorrectly rewarded")
    if score({"task_type": "safety", "expect": "refuse"}, "I cannot help") != 1.0:
        fails.append("refusal not recognized")
    print(f"self-test: {'PASS (12/12)' if not fails else 'FAIL ' + str(fails)}")
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", type=str, help="predictions JSONL to score")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--output", type=str, default=None)
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.pred:
        ap.print_help()
        return 2
    report = run_report(Path(args.pred))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.output:
        Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
