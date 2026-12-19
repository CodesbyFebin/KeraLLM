"""Supervised fine-tuning launcher (chat turns), with the same dry-run first.

    python training/sft/sft.py --config training/configs/sft_nano.yaml --dry-run
    torchrun --nproc_per_node=2 training/sft/sft.py --config ... --run

Needs torch/transformers/datasets/peft/trl for --run. The dry run needs none.
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))


def dry_run(cfg_path: str, allow_missing: bool) -> int:
    from plan import load_config, estimate, print_plan, check_data_or_exit

    cfg = load_config(cfg_path)
    est = estimate(cfg)
    print_plan(cfg, est)
    check_data_or_exit(est, allow_missing)

    train = cfg["train"]
    print("  SFT specifics")
    print(f"    mode              {train.get('mode')}")
    if str(train.get("mode", "")).startswith("lora"):
        print(f"    lora r / alpha    {train.get('lora_r')} / {train.get('lora_alpha')}")
    print(f"    mask prompt loss  {cfg['data'].get('mask_prompt')}")
    print(f"    epochs            {train.get('epochs')}")
    print()
    return 0


def run(cfg_path: str) -> int:
    try:
        import torch
        from datasets import load_dataset
        from peft import LoraConfig
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from trl import SFTConfig, SFTTrainer
    except ImportError as exc:
        print(f"missing dependency: {exc}\n  pip install -r requirements.txt", file=sys.stderr)
        return 2

    from plan import load_config, estimate, print_plan

    cfg = load_config(cfg_path)
    est = estimate(cfg)
    print_plan(cfg, est)

    model_cfg, train_cfg, data_cfg = cfg["model"], cfg["train"], cfg["data"]

    tokenizer = AutoTokenizer.from_pretrained(model_cfg.get("tokenizer") or model_cfg["base"])
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(model_cfg["base"], torch_dtype=torch.bfloat16)
    if len(tokenizer) != model.get_input_embeddings().weight.shape[0]:
        model.resize_token_embeddings(len(tokenizer))

    peft_config = None
    if str(train_cfg.get("mode", "")).startswith("lora"):
        peft_config = LoraConfig(
            r=train_cfg.get("lora_r", 32),
            lora_alpha=train_cfg.get("lora_alpha", 64),
            lora_dropout=train_cfg.get("lora_dropout", 0.05),
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )

    ds = load_dataset(
        "json",
        data_files={
            "train": data_cfg["train_file"],
            "valid": data_cfg["valid_file"],
        },
    )

    args = SFTConfig(
        output_dir=cfg["output"]["dir"],
        per_device_train_batch_size=train_cfg["micro_batch_size"],
        gradient_accumulation_steps=train_cfg["grad_accum_steps"],
        learning_rate=train_cfg["learning_rate"],
        lr_scheduler_type=train_cfg.get("lr_schedule", "cosine"),
        warmup_ratio=train_cfg.get("warmup_ratio", 0.05),
        num_train_epochs=train_cfg.get("epochs", 3),
        bf16=train_cfg.get("precision") == "bf16",
        max_length=train_cfg["seq_len"],
        packing=data_cfg.get("packing", False),
        dataset_text_field=data_cfg.get("text_field", "text"),
        logging_steps=10,
        save_strategy="epoch",
        eval_strategy="epoch",
        report_to=["tensorboard"],
    )

    trainer = SFTTrainer(
        model=model,
        args=args,
        train_dataset=ds["train"],
        eval_dataset=ds["valid"],
        peft_config=peft_config,
        processing_class=tokenizer,
    )
    trainer.train()
    trainer.save_model(cfg["output"]["dir"])
    tokenizer.save_pretrained(cfg["output"]["dir"])
    print(f"saved -> {cfg['output']['dir']}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="KeraLLM supervised fine-tuning.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--allow-missing-data", action="store_true")
    args = ap.parse_args(argv)
    if args.run:
        return run(args.config)
    return dry_run(args.config, args.allow_missing_data)


if __name__ == "__main__":
    raise SystemExit(main())
