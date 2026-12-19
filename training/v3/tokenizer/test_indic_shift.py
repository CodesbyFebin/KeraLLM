"""Real tokenizer assets, Malayalam/Manglish, digit scripts and streaming decode."""
import indic_shift
from compare_indic_shift import compare


def main():
    texts = [
        "മലയാളം ഒരു ദ്രാവിഡ ഭാഷയാണ്",
        "  അവൻ Python code എഴുതുന്നു  ",
        "കൂട്ടക്ഷരങ്ങൾ ചില്ലുകൾ ൧൨൩ 123",
        "കൊച്ചി\nതിരുവനന്തപുരം\tകേരളം 🌴",
    ]
    result = compare(texts)
    assert len(result["results"]) == 2
    assert [row["vocab_size"] for row in result["results"]] == [131072, 262144]
    for row in result["results"]:
        assert row["exact_roundtrips"] == len(texts) and row["tokens"] > 0
        assert len(row["tokenizer_sha256"]) == 64
    for name in ("131k", "262k"):
        tokenizer = indic_shift.load(name)
        for text in texts:
            ids = tokenizer.encode(text)
            stream = tokenizer.stream_decoder()
            actual = "".join(stream.step(token) for token in ids) + stream.flush()
            assert actual == text
    print("PASS: both official Indic Shift vocabularies, Malayalam/Manglish round trips and actual streaming decode")


if __name__ == "__main__":
    main()
