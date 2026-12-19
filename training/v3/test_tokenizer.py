"""Train, save, reload and measure a real tokenizer on authored Malayalam text."""
from pathlib import Path
from tempfile import TemporaryDirectory

from tokenizers import Tokenizer

from tokenizer.train_tokenizers import train_bpe
from tokenizer.tokenizer_eval import eval_tokenizer


def main():
    with TemporaryDirectory() as tmp:
        corpus = Path(tmp) / "sample.txt"
        corpus.write_text("മലയാളം ഒരു ഭാഷയാണ്\nകേരളം എന്റെ നാടാണ്\nനമസ്കാരം സുഹൃത്തേ\n" * 20, encoding="utf-8")
        target = Path(tmp) / "tokenizer.json"
        train_bpe(512, str(target), "test-tokenizer", [str(corpus)], syllable_aware=True)
        tokenizer = Tokenizer.from_file(str(target))
        text = "മലയാളം ഒരു ഭാഷയാണ്"
        encoded = tokenizer.encode(text)
        assert encoded.ids and tokenizer.decode(encoded.ids) == text
        result = eval_tokenizer(tokenizer, "test-tokenizer")
        assert result["malayalam"]["tokens"] > 0
        print("Real tokenizer roundtrip and evaluation passed:", len(encoded.ids), "tokens")


if __name__ == "__main__":
    main()
