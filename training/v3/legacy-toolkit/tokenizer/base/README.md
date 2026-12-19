# Put the base tokenizer here

`tokenizer/expand_tokenizer.py` and `make tokenizer-expand` expect
`tokenizer/base/tokenizer.json` — the tokenizer of the model you are starting from.

Get it from the base model's repository, for example:

```bash
# Qwen3-0.6B (the Nano tier's base)
huggingface-cli download Qwen/Qwen3-0.6B tokenizer.json --local-dir tokenizer/base
```

Any Hugging Face causal LM works the same way. Keep the file out of git if the
model's licence restricts redistribution — add `tokenizer/base/*.json` to
`.gitignore` and let each developer download it.
