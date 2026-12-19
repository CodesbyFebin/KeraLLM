#!/usr/bin/env python3
"""KeraLLM — DPO alignment (TRL DPOTrainer).

STATUS: PROPOSED — requires GPU + preference data (datasets/sft/ml_preferences.jsonl,
format: {"prompt": [...messages], "chosen": ..., "rejected": ...}).
Collect preferences from: KeraBench safety/bias rubric runs, human review of SFT
outputs, and translation-quality pairs. Not executed in this build environment.
"""

import argparse
import os

import torch
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import DPOConfig, DPOTrainer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default="./runs/kerallm-sft-v1/final")
    ap.add_argument("--data", default="datasets/sft/ml_preferences.jsonl")
    ap.add_argument("--output", default="./runs/kerallm-dpo-v1")
    ap.add_argument("--beta", type=float, default=0.1)
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.policy)
    model = AutoModelForCausalLM.from_pretrained(args.policy, dtype=torch.bfloat16)
    ref_model = AutoModelForCausalLM.from_pretrained(args.policy, dtype=torch.bfloat16)

    ds = load_dataset("json", data_files=args.data, split="train")

    cfg = DPOConfig(
        output_dir=args.output,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=32,
        learning_rate=5e-7,  # DPO wants very low LR
        lr_scheduler_type="cosine",
        num_train_epochs=1,
        beta=args.beta,
        max_prompt_length=2048,
        max_length=4096,
        bf16=torch.cuda.is_bf16_supported(),
        gradient_checkpointing=True,
        logging_steps=10,
        report_to="mlflow",
    )

    trainer = DPOTrainer(
        model=model,
        ref_model=ref_model,
        args=cfg,
        train_dataset=ds,
        processing_class=tok,
    )
    trainer.train()
    trainer.save_model(os.path.join(args.output, "final"))
    tok.save_pretrained(os.path.join(args.output, "final"))
    print("DPO complete:", os.path.join(args.output, "final"))


if __name__ == "__main__":
    main()
