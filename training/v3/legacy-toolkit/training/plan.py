"""Training-run arithmetic: turn a config into tokens, steps, memory and GPU-hours.

This exists so nobody starts a 3-day run on a config whose batch maths is wrong.
`cpt.py` and `sft.py` call it before touching torch, and it works with no GPU
and no torch installed — which is what makes it testable in CI.

Every throughput number is an ASSUMPTION, taken from the config, not a
measurement. They are marked as such in the output. Measure your own on one
step before you trust the total.
"""

from __future__ import annotations

import json
import os
import sys

import yaml

# Rough VRAM per parameter for training, by precision and optimiser choice.
# Full fine-tuning of a 0.6B model in bf16 + AdamW ≈ 12-16 bytes/param.
BYTES_PER_PARAM = {
    "full_bf16_adamw": 16,
    "full_bf16_adamw_8bit": 10,
    "lora_bf16": 4,  # frozen base + small adapters, activations dominate
    "qlora_4bit": 3,
}


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise SystemExit(f"{path}: config must be a mapping")
    return cfg


def estimate(cfg: dict) -> dict:
    """Return the run arithmetic for a config. Pure function, no side effects."""
    model = cfg.get("model", {})
    data = cfg.get("data", {})
    train = cfg.get("train", {})

    params = float(model.get("params_billions", 0.6)) * 1e9
    seq_len = int(train.get("seq_len", 4096))
    micro = int(train.get("micro_batch_size", 1))
    accum = int(train.get("grad_accum_steps", 1))
    gpus = int(cfg.get("hardware", {}).get("gpus", 1))

    epochs = train.get("epochs")
    target_tokens = float(train.get("target_tokens", 0))
    tokens_per_step = seq_len * micro * accum * gpus
    steps = 0
    mode_of_sizing = "tokens"

    if target_tokens:
        steps = int(target_tokens // tokens_per_step)
    elif train.get("target_steps"):
        steps = int(train["target_steps"])
        target_tokens = steps * tokens_per_step
    elif epochs:
        # SFT sizing: epochs over a fixed example count. Sequences here are short,
        # so counting examples is more honest than pretending every row fills seq_len.
        mode_of_sizing = "epochs"
        samples = train.get("estimated_samples")
        if not samples:
            path = data.get("train_file")
            if path and os.path.exists(path):
                with open(path, "rb") as fh:
                    samples = sum(1 for _ in fh)
        if not samples:
            raise SystemExit(
                "config needs train.target_tokens, train.target_steps, or "
                "train.estimated_samples (or a train_file that exists) for epoch sizing"
            )
        avg_tokens = float(train.get("avg_tokens_per_example", 400))
        examples_per_step = micro * accum * gpus
        steps = int(-(-samples * epochs // examples_per_step))  # ceil
        target_tokens = samples * epochs * avg_tokens
        tokens_per_step = int(target_tokens / max(steps, 1))
    else:
        raise SystemExit("config needs train.target_tokens, target_steps or epochs")

    throughput = float(train.get("assumed_tokens_per_second_per_gpu", 0))
    gpu_hours = None
    wall_hours = None
    if throughput > 0:
        gpu_hours = target_tokens / throughput / 3600
        wall_hours = gpu_hours / gpus

    mode = train.get("mode", "full_bf16_adamw")
    bytes_per_param = BYTES_PER_PARAM.get(mode, 16)
    weights_gb = params * bytes_per_param / 1e9

    # activation memory is the other half; 2 bytes x layers is a crude but useful bound
    layers = int(model.get("layers", 28))
    hidden = int(model.get("hidden_size", 1024))
    activation_gb = (seq_len * micro * hidden * layers * 2) / 1e9

    data_check = []
    for key in ("train_file", "valid_file"):
        path = data.get(key)
        if path:
            data_check.append(
                {
                    "key": key,
                    "path": path,
                    "exists": os.path.exists(path),
                    "bytes": os.path.getsize(path) if os.path.exists(path) else 0,
                }
            )

    return {
        "model": model.get("base", "?"),
        "params_billions": round(params / 1e9, 3),
        "precision": train.get("precision", "bf16"),
        "tuning_mode": mode,
        "gpus": gpus,
        "seq_len": seq_len,
        "micro_batch_size": micro,
        "grad_accum_steps": accum,
        "sizing": mode_of_sizing,
        "tokens_per_step": int(tokens_per_step),
        "target_tokens": int(target_tokens),
        "optimizer_steps": steps,
        "epochs": epochs,
        "learning_rate": train.get("learning_rate"),
        "assumed_tokens_per_second_per_gpu": throughput,
        "estimated_gpu_hours": round(gpu_hours, 1) if gpu_hours else None,
        "estimated_wall_hours": round(wall_hours, 1) if wall_hours else None,
        "weights_vram_gb": round(weights_gb, 1),
        "activation_vram_gb_estimate": round(activation_gb, 1),
        "vram_note": "weights + activations + fragmentation; the real number comes from one step",
        "data": data_check,
        "warnings": _warnings(cfg, weights_gb + activation_gb, steps),
    }


def _warnings(cfg: dict, vram_gb: float, steps: int) -> list[str]:
    out = []
    gpu_mem = float(cfg.get("hardware", {}).get("vram_gb", 80))
    if vram_gb > gpu_mem * 0.9:
        out.append(
            f"estimated {vram_gb:.0f} GB > 90% of {gpu_mem:.0f} GB — lower micro_batch_size "
            f"or switch train.mode to lora_bf16"
        )
    if steps < 500:
        out.append(f"only {steps} optimizer steps — the LR schedule will barely move")
    if not cfg.get("train", {}).get("assumed_tokens_per_second_per_gpu"):
        out.append("no throughput assumption in the config: GPU-hours not estimated")
    return out


def print_plan(cfg: dict, est: dict, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps(est, indent=2, ensure_ascii=False))
        return

    print(f"\n  run plan · {est['model']} · {est['tuning_mode']}")
    print("  " + "-" * 62)
    rows = [
        ("parameters", f"{est['params_billions']}B"),
        ("GPUs", str(est["gpus"])),
        ("sequence length", f"{est['seq_len']}"),
        ("micro batch x accum", f"{est['micro_batch_size']} x {est['grad_accum_steps']}"),
        ("tokens per step", f"{est['tokens_per_step']:,}"),
        ("target tokens", f"{est['target_tokens']:,}"),
        ("optimizer steps", f"{est['optimizer_steps']:,}"),
        ("learning rate", f"{est['learning_rate']}"),
        ("weights VRAM", f"~{est['weights_vram_gb']} GB"),
        ("activations VRAM", f"~{est['activation_vram_gb_estimate']} GB (estimate)"),
    ]
    if est["estimated_gpu_hours"]:
        rows.append(
            (
                "GPU-hours",
                f"~{est['estimated_gpu_hours']} (at "
                f"{est['assumed_tokens_per_second_per_gpu']:,} tok/s/GPU — assumption)",
            )
        )
        rows.append(("wall clock", f"~{est['estimated_wall_hours']} h"))
    for k, v in rows:
        print(f"  {k:22s} {v}")

    if est["data"]:
        print("\n  data")
        for d in est["data"]:
            mark = "ok " if d["exists"] else "MISSING"
            print(f"    {mark} {d['key']:12s} {d['path']}  ({d['bytes'] / 1e6:.2f} MB)")

    if est["warnings"]:
        print("\n  warnings")
        for w in est["warnings"]:
            print(f"    ! {w}")
    print()


def check_data_or_exit(est: dict, allow_missing: bool) -> None:
    missing = [d for d in est["data"] if not d["exists"]]
    if missing and not allow_missing:
        for d in missing:
            print(f"missing {d['key']}: {d['path']}", file=sys.stderr)
        raise SystemExit(
            "build the dataset first (datasets/pipelines/build_dataset.py) or pass --allow-missing-data"
        )
