"""KeraTranslate evaluation: Helsinki-NLP opus-mt-en-ml (int8 ONNX export by
OpenVoiceOS-Model-Exports) with greedy decoding on onnxruntime.

Usage:
  python eval-keratranslate.py [cases.jsonl] [--out results.json] [--repo REPO]

Requires: onnxruntime, transformers (<5, without torch), sentencepiece, huggingface_hub.
The model is downloaded from Hugging Face; scoring uses the same rules as score.mjs
(malayalam_any: >= min_chars Malayalam letters and one of the expected keywords).
"""
import argparse, json, os, re, sys
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

REPO = "OpenVoiceOS-Model-Exports/opus-mt-en-ml-onnx"
ML = re.compile(r"[\u0D00-\u0D7F]")

def load_model(repo):
    path = snapshot_download(repo, allow_patterns=["int8/*", "config.json", "generation_config.json", "vocab.json", "tokenizer_config.json", "special_tokens_map.json", "source.spm", "target.spm"])
    base = os.path.join(path, "int8")
    tok = AutoTokenizer.from_pretrained(base)
    enc = ort.InferenceSession(os.path.join(base, "encoder_model.onnx"))
    dec = ort.InferenceSession(os.path.join(base, "decoder_model.onnx"))
    return tok, enc, dec

def translate(tok, enc, dec, text, max_new=64):
    batch = tok([text], return_tensors="np")
    ids = batch["input_ids"].astype(np.int64); mask = batch["attention_mask"].astype(np.int64)
    enc_out = enc.run(None, {"input_ids": ids, "attention_mask": mask})[0]
    dec_ids = np.array([[tok.pad_token_id or 65000]], dtype=np.int64)
    for _ in range(max_new):
        logits = dec.run(None, {"input_ids": dec_ids, "encoder_attention_mask": mask, "encoder_hidden_states": enc_out})[0]
        nxt = int(logits[0, -1].argmax())
        if nxt == tok.eos_token_id:
            break
        dec_ids = np.concatenate([dec_ids, np.array([[nxt]], dtype=np.int64)], axis=1)
    return tok.decode(dec_ids[0], skip_special_tokens=True).strip()

def passed(text, check):
    if check.get("type") != "malayalam_any":
        return False
    return len(ML.findall(text)) >= check.get("min_chars", 1) and any(k.lower() in text.lower() for k in check["any"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="?", default=os.path.join(os.path.dirname(__file__), "malayalam-200.jsonl"))
    ap.add_argument("--out")
    ap.add_argument("--repo", default=REPO)
    args = ap.parse_args()
    cases = [json.loads(l) for l in open(args.cases, encoding="utf-8") if l.strip()]
    cases = [c for c in cases if c["category"] == "translation"]
    tok, enc, dec = load_model(args.repo)
    results = []
    for c in cases:
        src = c["prompt"].split(": ", 1)[1]
        out = translate(tok, enc, dec, src)
        results.append({"id": c["id"], "source": src, "output": out, "passed": passed(out, c["check"])})
    ok = sum(r["passed"] for r in results)
    summary = {"engine": "KeraTranslate — opus-mt-en-ml int8 ONNX (OpenVoiceOS-Model-Exports)", "repo": args.repo, "total": len(results), "passed": ok, "accuracy": round(ok / len(results), 3) if results else 0, "results": results}
    if args.out:
        json.dump(summary, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for r in results:
        print(("PASS" if r["passed"] else "FAIL"), r["id"], "|", r["source"], "=>", r["output"])
    print("SUMMARY", json.dumps({k: summary[k] for k in ("total", "passed", "accuracy")}))

if __name__ == "__main__":
    main()
