# Training & evaluation

Use datasets whose terms permit training, evaluation and redistribution.
Record source revisions, consent, usage rights, preprocessing and split provenance.
The pipeline does NFC Unicode normalization and exact hash deduplication; it
does not guarantee PII removal, approximate deduplication or dataset quality.

```bash
pip install -e '.[train]'
python -m training.data.pipeline --input corpus.jsonl --output data/clean.jsonl
python -m training.models.tokenizer --input data/clean.jsonl --output checkpoints/tokenizer
bash training/scripts/train_pretrain.sh --model /path/to/model --dataset data/clean.jsonl --output checkpoints/pretrain --steps 100
bash training/scripts/train_sft.sh --model checkpoints/pretrain --dataset sft.jsonl --output checkpoints/sft
bash training/scripts/train_dpo.sh --model checkpoints/sft --dataset dpo.jsonl --output checkpoints/dpo
bash training/scripts/export_weights.sh checkpoints/dpo
```

For scratch pretraining provide a compatible config/tokenizer directory and
--from-scratch. For SFT provide messages arrays ending in an assistant reply;
the chosen tokenizer must have a compatible chat template. For DPO provide
prompt, chosen and rejected. The toolkit does not construct a 7B architecture
or claim a trained model. It uses genuine Transformers Trainer / TRL DPOTrainer.
GPU/multi-node validation and reviewed training hyperparameters remain required.

Run an exact-match baseline against a real running model:
```bash
python -m training.eval.run_evals --input training/eval/cases.jsonl --output reports/eval.jsonl
```
The small starter cases are not a representative benchmark: use held-out
MMLU, code-switching, tool-calling and safety suites with appropriate metrics.
The evaluator reports actual completions and exits nonzero on failures.
