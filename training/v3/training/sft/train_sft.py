#!/usr/bin/env python3
"""KeraLLM — SFT training script (TRL SFTTrainer).

STATUS: PROPOSED — requires GPU + the sft dataset (benchmarks/kerabench and
datasets/registry.yaml describe sources). This script is runnable as-is once
dependencies exist (pip install trl transformers datasets peft accelerate)
and datasets are staged; it has not been executed in this build environment.

Data format: JSONL with {"messages": [{"role": ..., "content": ...}, ...]}
The chat template comes from the base model; kerallm-bpe tokenizers ship a
GPT-2-style template in tokenizer_config.json when used.
"""

import argparse
import os

import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", help="YAML config from training/configs/ (optional)")
    ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--data", default="datasets/sft/ml_instructions.jsonl")
    ap.add_argument("--output", default="./runs/kerallm-sft-v1")
    ap.add_argument("--lora", action="store_true", help="LoRA instead of full FT")
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=1e-5)
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForCausalLM.from_pretrained(
        args.base,
        dtype=torch.bfloat16,
        attn_implementation="flash_attention_2" if torch.cuda.is_available() else "sdpa",
    )

    ds = load_dataset("json", data_files=args.data, split="train")

    peft_cfg = None
    if args.lora:
        peft_cfg = LoraConfig(
            r=64,
            lora_alpha=128,
            lora_dropout=0.05,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
            task_type="CAUSAL_LM",
        )

    cfg = SFTConfig(
        output_dir=args.output,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=16,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_ratio=0.03,
        bf16=torch.cuda.is_bf16_supported(),
        gradient_checkpointing=True,
        logging_steps=10,
        save_steps=500,
        save_total_limit=3,
        report_to="mlflow",
        max_length=4096,
        packing=True,
    )

    trainer = SFTTrainer(
        model=model,
        args=cfg,
        train_dataset=ds,
        processing_class=tok,
        peft_config=peft_cfg,
    )
    trainer.train()
    trainer.save_model(os.path.join(args.output, "final"))
    tok.save_pretrained(os.path.join(args.output, "final"))
    print("SFT complete:", os.path.join(args.output, "final"))


if __name__ == "__main__":
    main()
