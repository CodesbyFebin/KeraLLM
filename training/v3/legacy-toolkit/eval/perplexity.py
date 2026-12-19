"""Perplexity of a held-out corpus, from an API or from a local checkpoint.

Two backends:

  api — asks an OpenAI-compatible server to echo the prompt with token logprobs
        (vLLM supports this; some servers do not). No torch needed.
  hf  — loads the model with transformers and scores with a sliding window.
        Needs torch; use it when the API cannot echo logprobs.

Perplexity is reported per token, with the number of tokens actually scored, so a
score cannot be inflated by silently skipping long documents.

    python eval/perplexity.py --backend api --endpoint http://127.0.0.1:8000/v1 \
        --model KeraLLM-Nano --file datasets/build/valid.jsonl

    python eval/perplexity.py --backend hf --model runs/nano-cpt --file valid.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from urllib import error, request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "datasets", "pipelines"))

from normalize import iter_jsonl, normalize  # noqa: E402


def load_texts(path: str, field: str, limit: int, max_chars: int) -> list[str]:
    out = []
    for _, rec in iter_jsonl(path):
        text = normalize(rec.get(field, ""))
        if len(text) < 40:  # too short to say anything about PPL
            continue
        out.append(text[:max_chars])
        if len(out) >= limit:
            break
    return out


# ------------------------------------------------------------------ api ------
def token_logprobs(endpoint: str, model: str, text: str, api_key: str, timeout: int = 120) -> list[float]:
    """Return the logprob of each prompt token, via echo=true on /completions."""
    url = endpoint.rstrip("/") + "/completions"
    payload = json.dumps(
        {
            "model": model,
            "prompt": text,
            "echo": True,
            "max_tokens": 1,
            "temperature": 0.0,
            "logprobs": 1,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = request.Request(url, data=payload, headers=headers, method="POST")
    with request.urlopen(req, timeout=timeout) as res:
        body = json.loads(res.read().decode("utf-8"))

    lp = ((body.get("choices") or [{}])[0].get("logprobs") or {}).get("token_logprobs")
    if lp is None:
        raise RuntimeError(
            "server did not return token_logprobs — this endpoint cannot do echo scoring; "
            "use --backend hf, or run vLLM which supports echo=true"
        )
    # the first prompt token has no logprob; the last entry belongs to the generated token
    return [float(x) for x in lp[:-1] if x is not None]


def perplexity_api(texts: list[str], endpoint: str, model: str, api_key: str) -> dict:
    total_logprob = 0.0
    total_tokens = 0
    per_doc = []
    for i, text in enumerate(texts):
        try:
            lps = token_logprobs(endpoint, model, text, api_key)
        except (error.HTTPError, error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            print(f"  doc {i}: {exc}", file=sys.stderr)
            if isinstance(exc, RuntimeError):
                raise
            continue
        if not lps:
            continue
        total_logprob += sum(lps)
        total_tokens += len(lps)
        per_doc.append({"doc": i, "tokens": len(lps), "ppl": round(math.exp(-sum(lps) / len(lps)), 3)})
    if not total_tokens:
        raise SystemExit("no tokens scored — check the endpoint and the corpus")
    return {
        "backend": "api",
        "model": model,
        "documents": len(per_doc),
        "tokens_scored": total_tokens,
        "perplexity": round(math.exp(-total_logprob / total_tokens), 3),
        "per_doc": per_doc,
    }


# ------------------------------------------------------------------- hf ------
def perplexity_hf(texts: list[str], model_path: str, window: int, stride: int) -> dict:
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError:
        raise SystemExit("--backend hf needs torch and transformers: pip install -r requirements.txt")

    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=torch.bfloat16)
    model.eval()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)

    total_nll = 0.0
    total_tokens = 0
    per_doc = []

    for i, text in enumerate(texts):
        ids = tokenizer(text, return_tensors="pt").input_ids.to(device)
        n = ids.size(1)
        if n < 2:
            continue
        doc_nll, doc_tokens = 0.0, 0
        # sliding window: each pass scores `stride` new tokens, context comes free
        for start in range(0, n - 1, stride):
            end = min(start + window, n)
            chunk = ids[:, start:end]
            if chunk.size(1) < 2:
                break
            target = chunk.clone()
            with torch.no_grad():
                out = model(chunk, labels=target)
                # HF averages over the window; rescale to the tokens this pass owns
                scored = chunk.size(1) - 1
                doc_nll += out.loss.item() * scored
                doc_tokens += scored
            if end == n:
                break
        if doc_tokens:
            total_nll += doc_nll
            total_tokens += doc_tokens
            per_doc.append({"doc": i, "tokens": doc_tokens, "ppl": round(math.exp(doc_nll / doc_tokens), 3)})

    if not total_tokens:
        raise SystemExit("no tokens scored — corpus too short for the window size")
    return {
        "backend": "hf",
        "model": model_path,
        "documents": len(per_doc),
        "tokens_scored": total_tokens,
        "perplexity": round(math.exp(total_nll / total_tokens), 3),
        "note": "sliding window double-counts the overlap; comparable across runs, not to a "
        "different window/stride",
        "per_doc": per_doc,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Perplexity over a held-out corpus.")
    ap.add_argument("--backend", choices=["api", "hf"], default="api")
    ap.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--file", required=True, help="jsonl corpus (valid.jsonl)")
    ap.add_argument("--field", default="text")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--max-chars", type=int, default=4000)
    ap.add_argument("--window", type=int, default=1024)
    ap.add_argument("--stride", type=int, default=512)
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--out", help="write the full result as JSON here")
    args = ap.parse_args(argv)

    texts = load_texts(args.file, args.field, args.limit, args.max_chars)
    if not texts:
        raise SystemExit(f"no usable text in {args.file}")
    print(f"scoring {len(texts)} documents from {args.file}", file=sys.stderr)

    if args.backend == "api":
        result = perplexity_api(texts, args.endpoint, args.model, os.environ.get(args.api_key_env, ""))
    else:
        result = perplexity_hf(texts, args.model, args.window, args.stride)

    brief = {k: v for k, v in result.items() if k != "per_doc"}
    print(json.dumps(brief, indent=2, ensure_ascii=False))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
        print(f"full result -> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
