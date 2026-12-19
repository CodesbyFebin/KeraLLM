#!/usr/bin/env python3
"""KeraLLM — continued pretraining (TRL SFTTrainer on raw text with packing).

STATUS: PROPOSED — requires GPU. Reads the versioned parquet produced by
datasets/pipelines/pipeline.py. Not executed in this build environment.
"""

import argparse
import os

import torch
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--dataset", default="datasets/processed/v1/ml_clean.parquet")
    ap.add_argument("--output", default="./runs/kerallm-cpt-v1")
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seq-len", type=int, default=4096)
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForCausalLM.from_pretrained(
        args.base,
        dtype=torch.bfloat16,
        attn_implementation="flash_attention_2" if torch.cuda.is_available() else "sdpa",
    )
    ds = load_dataset("parquet", data_files=args.dataset, split="train")

    cfg = SFTConfig(
        output_dir=args.output,
        dataset_text_field="text",
        packing=True,
        max_length=args.seq_len,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=8,
        gradient_accumulation_steps=16,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_ratio=0.03,
        weight_decay=0.1,
        adam_beta2=0.95,
        bf16=torch.cuda.is_bf16_supported(),
        gradient_checkpointing=True,
        logging_steps=10,
        save_steps=500,
        save_total_limit=3,
        report_to="mlflow",
        mlflow_experiment_name="kerallm-cpt",
    )
    trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds, processing_class=tok)
    trainer.train()
    trainer.save_model(os.path.join(args.output, "final"))
    tok.save_pretrained(os.path.join(args.output, "final"))
    print("CPT complete:", os.path.join(args.output, "final"))


if __name__ == "__main__":
    main()
