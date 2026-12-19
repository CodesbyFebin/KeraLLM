"""Execute real Parquet generation, duplicate detection and Malayalam marks checks."""
import json
import tempfile
from pathlib import Path

import pyarrow.parquet as pq

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "datasets/pipelines"))
from pipeline import quality_flags, run  # noqa: E402


def main():
    text = (
        "മലയാളം കേരളത്തിലെ പ്രധാന ഭാഷയാണ്. വിവിധ പ്രദേശങ്ങളിൽ ഭാഷാശൈലികൾ വ്യത്യസ്തമാണ്. "
        "വിദ്യാർത്ഥികൾ പുസ്തകങ്ങൾ വായിക്കുകയും പുതിയ അറിവുകൾ നേടുകയും ചെയ്യുന്നു. "
        "കേരളത്തിന്റെ സംസ്കാരവും ചരിത്രവും സാഹിത്യവും ഭാഷയിൽ പ്രതിഫലിക്കുന്നു. "
        "പഠനത്തിലൂടെ ഭാഷയുടെ സവിശേഷതകളും വൈവിധ്യവും മനസ്സിലാക്കാം. "
        "പ്രകൃതിയും പരിസ്ഥിതിയും സംരക്ഷിക്കുന്നത് നമ്മുടെ ഉത്തരവാദിത്വമാണ്. "
        "സാഹിത്യകൃതികൾ സമൂഹത്തിന്റെ ജീവിതത്തെ വിശദമായി അവതരിപ്പിക്കുന്നു. "
    )
    assert "high_symbol_ratio" not in quality_flags(text)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        records = [
            {
                "id": str(i),
                "title": "Authored test",
                "text": text + " test@example.invalid",
                "url": "https://example.invalid/test",
                "revision_id": 1,
                "revision_ts": "2026-12-19",
                "source": "authored test",
                "license": "test fixture",
            }
            for i in range(2)
        ]
        raw = root / "raw.jsonl"
        raw.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records), encoding="utf-8")
        manifest = run(str(raw), str(root / "clean"))
        assert manifest["final_stats"]["documents"] == 1
        assert manifest["stage_yields"]["after_exact_dedup"] == 1
        rows = pq.read_table(root / "clean/v1/ml_clean.parquet").to_pylist()
        assert len(rows) == 1 and "[REDACTED]" in rows[0]["text"]
        assert "test@example.invalid" not in rows[0]["text"]
        print("Real Parquet roundtrip, exact dedup, Malayalam mark handling and PII gate passed")


if __name__ == "__main__":
    main()
