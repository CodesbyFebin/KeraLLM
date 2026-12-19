"""Train a real byte-level BPE tokenizer over Malayalam/English corpus."""

import argparse
from training.data.pipeline import read_jsonl


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--vocab-size", type=int, default=16384)
    a = p.parse_args()
    from tokenizers import ByteLevelBPETokenizer
    from transformers import PreTrainedTokenizerFast

    tokenizer = ByteLevelBPETokenizer()
    tokenizer.train_from_iterator(
        (r["text"] for r in read_jsonl(a.input)),
        vocab_size=a.vocab_size,
        special_tokens=["<pad>", "<s>", "</s>", "<unk>"],
    )
    wrapped = PreTrainedTokenizerFast(
        tokenizer_object=tokenizer._tokenizer,
        pad_token="<pad>",
        bos_token="<s>",
        eos_token="</s>",
        unk_token="<unk>",
    )
    wrapped.save_pretrained(a.output)


if __name__ == "__main__":
    main()
