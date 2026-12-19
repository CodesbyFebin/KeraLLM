"""Continued pretraining launcher for the KeraLLM tiers.

Always run --dry-run first: it prints tokens/step, optimizer steps, VRAM and
GPU-hours from the config, without needing torch or a GPU.

    python training/pretrain/cpt.py --config training/configs/cpt_nano.yaml --dry-run
    torchrun --nproc_per_node=4 training/pretrain/cpt.py \
        --config training/configs/cpt_nano.yaml --run

The --run path needs: torch, transformers, datasets, accelerate, deepspeed.
It is deliberately thin — the value of this repo is the data and the evaluation,
not a hand-rolled trainer. Everything not shown here is stock HF Trainer.
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # training/


def dry_run(cfg_path: str, allow_missing: bool) -> int:
    from plan import load_config, estimate, print_plan, check_data_or_exit

    cfg = load_config(cfg_path)
    est = estimate(cfg)
    print_plan(cfg, est)
    check_data_or_exit(est, allow_missing)
    return 0


def run(cfg_path: str) -> int:
    try:
        import torch
        from datasets import load_dataset
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            DataCollatorForLanguageModeling,
            Trainer,
            TrainingArguments,
        )
    except ImportError as exc:
        print(
            f"missing dependency: {exc}\n"
            f"  pip install -r requirements.txt\n"
            f"  (or use --dry-run, which needs none of them)",
            file=sys.stderr,
        )
        return 2

    from plan import load_config, estimate, print_plan

    cfg = load_config(cfg_path)
    est = estimate(cfg)
    print_plan(cfg, est)

    model_cfg = cfg["model"]
    train_cfg = cfg["train"]
    data_cfg = cfg["data"]
    out_dir = cfg["output"]["dir"]

    tokenizer = AutoTokenizer.from_pretrained(
        model_cfg.get("tokenizer") or model_cfg["base"],
        trust_remote_code=model_cfg.get("trust_remote_code", False),
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        model_cfg["base"],
        torch_dtype=torch.bfloat16,
        trust_remote_code=model_cfg.get("trust_remote_code", False),
    )
    # vocabulary may have grown since the checkpoint was published
    if len(tokenizer) != model.get_input_embeddings().weight.shape[0]:
        print(
            f"resizing embeddings: {model.get_input_embeddings().weight.shape[0]} -> {len(tokenizer)}",
            file=sys.stderr,
        )
        model.resize_token_embeddings(len(tokenizer))

    raw = load_dataset(
        "json",
        data_files={
            "train": data_cfg["train_file"],
            "valid": data_cfg["valid_file"],
        },
    )

    seq_len = train_cfg["seq_len"]
    text_field = data_cfg.get("text_field", "text")

    def tokenize(batch):
        return tokenizer(batch[text_field], truncation=True, max_length=seq_len)

    tokenized = raw.map(
        tokenize,
        batched=True,
        remove_columns=raw["train"].column_names,
        num_proc=data_cfg.get("num_workers", 8),
    )

    if data_cfg.get("packing"):
        # concatenate everything, then cut into seq_len blocks: no padding waste
        def pack(batch):
            joined = {"input_ids": [], "attention_mask": []}
            buf_ids, buf_mask = [], []
            for ids, mask in zip(batch["input_ids"], batch["attention_mask"]):
                buf_ids += ids + [tokenizer.eos_token_id]
                buf_mask += mask + [1]
            for i in range(0, len(buf_ids) - seq_len + 1, seq_len):
                joined["input_ids"].append(buf_ids[i : i + seq_len])
                joined["attention_mask"].append(buf_mask[i : i + seq_len])
            return joined

        tokenized = tokenized.map(pack, batched=True, remove_columns=tokenized["train"].column_names)

    args = TrainingArguments(
        output_dir=out_dir,
        per_device_train_batch_size=train_cfg["micro_batch_size"],
        gradient_accumulation_steps=train_cfg["grad_accum_steps"],
        learning_rate=train_cfg["learning_rate"],
        lr_scheduler_type=train_cfg.get("lr_schedule", "cosine"),
        warmup_ratio=train_cfg.get("warmup_ratio", 0.03),
        weight_decay=train_cfg.get("weight_decay", 0.1),
        max_grad_norm=train_cfg.get("max_grad_norm", 1.0),
        bf16=train_cfg.get("precision") == "bf16",
        max_steps=est["optimizer_steps"],
        logging_steps=train_cfg.get("logging_steps", 10),
        save_steps=train_cfg.get("save_steps", 1000),
        eval_steps=train_cfg.get("eval_steps", 500),
        eval_strategy="steps",
        save_total_limit=3,
        report_to=["tensorboard"],
        deepspeed=cfg.get("hardware", {}).get("deepspeed"),
        dataloader_num_workers=data_cfg.get("num_workers", 8),
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["valid"],
        data_collator=DataCollatorForLanguageModeling(tokenizer, mlm=False),
    )
    trainer.train()
    trainer.save_model(out_dir)
    tokenizer.save_pretrained(out_dir)
    print(f"saved -> {out_dir}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="KeraLLM continued pretraining.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    ap.add_argument("--run", action="store_true", help="actually train")
    ap.add_argument("--allow-missing-data", action="store_true")
    args = ap.parse_args(argv)

    if args.run:
        return run(args.config)
    return dry_run(args.config, args.allow_missing_data)


if __name__ == "__main__":
    raise SystemExit(main())
