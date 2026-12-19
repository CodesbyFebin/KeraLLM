#!/usr/bin/env python3
"""Perplexity evaluation — GPU/model-weights required, NOT runnable in this build.

Perplexity needs forward passes over model weights. This repository has no trained
KeraLLM weights yet (training is GPU-gated; see docs/FUNDING_BRIEF.md), so this is a
runnable-when-weights-exist script, not a fake number generator.

Usage (once a checkpoint exists):
    python perplexity.py --model models/nano/checkpoint --dataset datasets/processed/v1/ml_clean.parquet
"""

import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="HF checkpoint dir with safetensors")
    ap.add_argument("--dataset", required=True, help="parquet from datasets/processed/")
    ap.add_argument("--max-tokens", type=int, default=200_000, help="eval budget")
    ap.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    args = ap.parse_args()

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError:
        raise SystemExit(
            "transformers + torch required for perplexity. No KeraLLM checkpoint "
            "exists yet — this script runs only after CPT produces one."
        )

    import pyarrow.parquet as pq

    if args.max_tokens < 2:
        ap.error("--max-tokens must be at least 2")
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, local_files_only=True).to(args.device)
    model.eval()

    text = "\n\n".join(pq.read_table(args.dataset, columns=["text"]).column("text").to_pylist())
    ids = tok(text, return_tensors="pt").input_ids[0][: args.max_tokens]

    nll, count = 0.0, 0
    stride = min(1024, getattr(model.config, "max_position_embeddings", 1024)) - 1
    if stride < 1:
        raise SystemExit("Model context must support at least two tokens")
    with torch.no_grad():
        for i in range(0, len(ids) - 1, stride):
            chunk = ids[i : i + stride + 1].to(args.device)
            if len(chunk) < 2:
                break
            out = model(chunk.unsqueeze(0), labels=chunk.unsqueeze(0))
            n_tokens = len(chunk) - 1
            nll += out.loss.item() * n_tokens
            count += n_tokens
    import math

    if not count:
        raise SystemExit("Not enough tokens to compute perplexity")
    print(f"perplexity: {math.exp(nll / count):.3f} over {count} tokens")


if __name__ == "__main__":
    main()
