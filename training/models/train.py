"""Actual causal-LM pretraining/continued training, SFT and DPO. No unpublished weights."""

import argparse


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stage", choices=["pretrain", "sft", "dpo"], required=True)
    p.add_argument("--model", required=True, help="HF model or local checkpoint/config")
    p.add_argument("--dataset", required=True, help="JSONL training data")
    p.add_argument("--output", required=True)
    p.add_argument("--max-length", type=int, default=1024)
    p.add_argument("--steps", type=int, default=100)
    p.add_argument("--from-scratch", action="store_true")
    a = p.parse_args()
    if a.from_scratch and a.stage != "pretrain":
        p.error("--from-scratch is only supported for pretrain")
    from datasets import load_dataset
    from transformers import (
        AutoConfig,
        AutoTokenizer,
        AutoModelForCausalLM,
        Trainer,
        TrainingArguments,
        DataCollatorForLanguageModeling,
    )

    tokenizer = AutoTokenizer.from_pretrained(a.model, trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = (
        AutoModelForCausalLM.from_config(AutoConfig.from_pretrained(a.model))
        if a.from_scratch
        else AutoModelForCausalLM.from_pretrained(a.model, trust_remote_code=False)
    )
    model.resize_token_embeddings(len(tokenizer))
    ds = load_dataset("json", data_files=a.dataset, split="train")
    settings = dict(
        output_dir=a.output,
        max_steps=a.steps,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        learning_rate=2e-5,
        report_to="none",
        save_safetensors=True,
        logging_steps=10,
    )
    if a.stage == "dpo":
        from trl import DPOTrainer, DPOConfig

        if not {"prompt", "chosen", "rejected"}.issubset(ds.column_names):
            p.error("DPO needs prompt/chosen/rejected columns")
        trainer = DPOTrainer(
            model=model,
            args=DPOConfig(**settings, max_length=a.max_length),
            train_dataset=ds,
            processing_class=tokenizer,
        )
    else:
        if a.stage == "sft":
            if "messages" not in ds.column_names:
                p.error("SFT needs messages column")

            def encode(row):
                # Mask context tokens: train only the final assistant completion.
                msgs = row["messages"]
                if not msgs or msgs[-1]["role"] != "assistant":
                    raise ValueError("SFT rows must end with an assistant reply")
                prefix = tokenizer.apply_chat_template(msgs[:-1], tokenize=False, add_generation_prompt=True)
                full = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False)
                if not full.startswith(prefix):
                    raise ValueError("Model chat template cannot identify completion boundary")
                prompt_ids = tokenizer(prefix, add_special_tokens=False)["input_ids"]
                ids = tokenizer(full, add_special_tokens=False, truncation=True, max_length=a.max_length)[
                    "input_ids"
                ]
                if ids[: len(prompt_ids)] != prompt_ids or len(ids) <= len(prompt_ids):
                    raise ValueError("SFT completion lost or token boundary ambiguous")
                return {
                    "input_ids": ids,
                    "attention_mask": [1] * len(ids),
                    "labels": [-100] * len(prompt_ids) + ids[len(prompt_ids) :],
                }

            from transformers import DataCollatorForSeq2Seq

            collator = DataCollatorForSeq2Seq(tokenizer=tokenizer, label_pad_token_id=-100)
        else:

            def encode(row):
                return tokenizer(row["text"], truncation=True, max_length=a.max_length)

            collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)
        encoded = ds.map(encode, remove_columns=ds.column_names)
        trainer = Trainer(
            model=model, args=TrainingArguments(**settings), train_dataset=encoded, data_collator=collator
        )
    trainer.train()
    trainer.save_model(a.output)
    tokenizer.save_pretrained(a.output)


if __name__ == "__main__":
    main()
