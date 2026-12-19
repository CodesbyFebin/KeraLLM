#!/usr/bin/env python3
"""Tokenizer evaluation for Malayalam — fragmentation, fertility, compression.

Metrics (computed on REAL tokenization of real text, never estimated):
  - fertility        : tokens per word (lower = better; >2.0 = severe fragmentation)
  - chars_per_token  : compression ratio (higher = better)
  - malayalam_only   : metrics restricted to pure-Malayalam words (the fragmentation story)
  - manglish         : romanized Malayalam text (transliteration robustness)
  - code_switch      : Malayalam-English mixed sentences
  - word_split_rate  : % of Malayalam words broken into >1 token beyond syllable norms

Loads any HF `tokenizer.json` (or files trained by train_tokenizers.py).
"""

import json
import os
import glob
from tokenizers import Tokenizer

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TRAINED = os.path.join(SCRIPT_DIR, "trained")
BASELINES = os.path.join(SCRIPT_DIR, "baselines")
OUT = os.path.join(SCRIPT_DIR, "eval")
os.makedirs(OUT, exist_ok=True)

# ---------------- evaluation text (real Malayalam, hand-authored) ----------------
ML_SENTENCES = [
    "കേരളത്തിലെ തലസ്ഥാനം തിരുവനന്തപുരം ആണ്",
    "മലയാളം ഇന്ത്യയിലെ ഒരു പ്രധാന ഭാഷയാണ്",
    "അതിരപ്പള്ളി വെള്ളച്ചാട്ടം തൃശ്ശൂർ ജില്ലയിലാണ് സ്ഥിതി ചെയ്യുന്നത്",
    "ഓണം കേരളത്തിലെ ഏറ്റവും പ്രധാനപ്പെട്ട ഉത്സവമാണ്",
    "കഥകളി കേരളത്തിന്റെ പരമ്പരാഗത നൃത്തകലയാണ്",
    "വേമ്പനാട് കായൽ ഇന്ത്യയിലെ ഏറ്റവും നീളം കൂടിയ കായലാണ്",
    "സർക്കാർ പുതിയ പദ്ധതികൾ പ്രഖ്യാപിച്ചു",
    "വിദ്യാർത്ഥികൾ പരീക്ഷയ്ക്ക് തയ്യാറെടുക്കുന്നു",
    "കാർഷിക മേഖലയിൽ സാങ്കേതിക വിദ്യയുടെ ഉപയോഗം വർദ്ധിച്ചു വരുന്നു",
    "ഈ പുസ്തകം വളരെ രസകരമായ വിവരങ്ങൾ നൽകുന്നു",
    "ആശുപത്രിയിൽ ഡോക്ടർമാർ രോഗികളെ പരിശോധിക്കുന്നു",
    "മീറ്റിംഗ് പിന്നീട് നടക്കും എന്ന് അറിയിച്ചു",
    "ടെക്നോളജി മേഖലയിൽ കേരളം മുന്നിട്ടു നിൽക്കുന്നു",
    "മത്സ്യബന്ധനം പല കുടുംബങ്ങളുടെയും ഉപജീവനമാർഗ്ഗമാണ്",
    "പാരിസ്ഥിതിക സന്തുലനം നിലനിർത്തേണ്ടത് അത്യന്താപേക്ഷിതമാണ്",
    "കൊച്ചിയിൽ വാട്ടർ മെട്രോ സർവീസ് ആരംഭിച്ചു",
    "സ്റ്റാർട്ടപ്പുകൾക്ക് ധനസഹായം ലഭിക്കുന്നതിനുള്ള പദ്ധതികൾ നിലവിലുണ്ട്",
    "വനങ്ങളിൽ പലതരം ജീവികളെ കാണാം",
    "സ്കൂൾ ക്രീഡാ മത്സരങ്ങൾ ഡിസംബറിൽ നടക്കും",
    "ഭക്ഷണ സുരക്ഷയെക്കുറിച്ചുള്ള പരിശീലന പരിപാടി സംഘടിപ്പിച്ചു",
]
MANGLISH_SENTENCES = [
    "Keralathile thalasthanam Thiruvananthapuram aanu",
    "Onam keralathile pradhamana utsavam aanu",
    "Malayalam indiaile oru pradhana bhasha aanu",
    "Njan malayalam padhikkunnu",
    "Athrappalli vellachattam Thrissur jillayil aanu sthithi cheyyunnathu",
    "Kochiyil water metro service aarambichu",
    "Ee paddhathi startuppukku dhana sahayam nalkunnu",
    "Vidyarthikal parikshakku thayyaruthakkunnu",
]
CODE_SWITCH_SENTENCES = [
    "Kerala tourism industry വളരെ വേഗം വളരുന്നു",
    "പുതിയ startup കമ്പനികൾ Kochi യിൽ തുടങ്ങുന്നു",
    "ഈ mobile app മലയാളം users നെ ലക്ഷ്യമിട്ടാണ്",
    "Machine learning സാങ്കേതികവിദ്യ കേരളത്തിൽ പ്രചാരത്തിലായി",
    "അടുത്ത week കായലും backwatersum സന്ദർശിക്കാം",
    "Government പുതിയ policy പ്രഖ്യാപിച്ചു",
]


def is_ml_word(w):
    ml = sum(1 for ch in w if "\u0d00" <= ch <= "\u0d7f")
    letters = sum(1 for ch in w if ch.isalnum())
    return letters > 0 and ml / letters >= 0.5


def eval_tokenizer(tok, name):
    def enc(s):
        return tok.encode(s).tokens

    def metrics(sentences, only_ml_words=False):
        tok_total = char_total = word_total = 0
        ml_words = ml_words_split = ml_tokens_in_ml_words = 0
        for s in sentences:
            toks = enc(s)
            tok_total += len(toks)
            char_total += len(s.replace(" ", ""))
            for w in s.split():
                if only_ml_words and not is_ml_word(w):
                    continue
                word_total += 1
                if is_ml_word(w):
                    ml_words += 1
                    wt = enc(w)
                    ml_tokens_in_ml_words += len(wt)
                    if len(wt) > 3:  # >3 tokens for one word = heavy fragmentation
                        ml_words_split += 1
        return {
            "tokens": tok_total,
            "chars_per_token": round(char_total / max(1, tok_total), 3),
            "words": word_total,
            "fertility": round(tok_total / max(1, word_total), 3),
            "ml_words": ml_words,
            "ml_heavy_fragmentation_rate": round(ml_words_split / max(1, ml_words), 4),
            "ml_tokens_per_ml_word": round(ml_tokens_in_ml_words / max(1, ml_words), 3),
        }

    return {
        "tokenizer": name,
        "vocab_size": tok.get_vocab_size(),
        "malayalam": metrics(ML_SENTENCES),
        "malayalam_words_only": metrics(ML_SENTENCES, only_ml_words=True),
        "manglish": metrics(MANGLISH_SENTENCES),
        "code_switch": metrics(CODE_SWITCH_SENTENCES),
    }


def main():
    results = []
    paths = []
    for p in sorted(glob.glob(os.path.join(BASELINES, "*.json"))):
        paths.append(("baseline", p))
    for p in sorted(glob.glob(os.path.join(TRAINED, "kerallm-*.json"))):
        paths.append(("kerallm", p))
    # any HF tokenizer.json dropped into baselines/ (e.g. Qwen2.5) is picked up too
    for kind, p in paths:
        try:
            tok = Tokenizer.from_file(p)
            name = os.path.basename(p).replace(".json", "")
            results.append(eval_tokenizer(tok, name))
            print(f"evaluated {name} (vocab {tok.get_vocab_size()})")
        except Exception as e:
            print(f"SKIP {p}: {e}")

    out_path = os.path.join(OUT, "tokenizer_eval_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "results": results,
                "eval_text": {
                    "ml_sentences": len(ML_SENTENCES),
                    "manglish": len(MANGLISH_SENTENCES),
                    "code_switch": len(CODE_SWITCH_SENTENCES),
                },
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print("\nwrote", out_path)

    # console table
    print(
        f"\n{'tokenizer':<28}{'vocab':>7}{'ml fertility':>14}{'ml tok/word':>13}{'heavy-frag':>12}{'chars/tok':>11}"
    )
    for r in results:
        m = r["malayalam_words_only"]
        print(
            f"{r['tokenizer']:<28}{r['vocab_size']:>7}{m['ml_tokens_per_ml_word']:>14}"
            f"{m['ml_tokens_per_ml_word']:>13}{m['ml_heavy_fragmentation_rate']:>12.1%}"
            f"{r['malayalam']['chars_per_token']:>11}"
        )


if __name__ == "__main__":
    main()
