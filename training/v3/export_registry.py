"""Export the reviewed metadata, never raw corpus text, to the browser dashboard."""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
TARGET = ROOT.parents[1] / "apps/web/studio/registry.json"


def export():
    def read_json(path):
        return json.loads((ROOT / path).read_text(encoding="utf-8"))

    registry = yaml.safe_load((ROOT / "datasets/registry.yaml").read_text(encoding="utf-8"))
    return {
        "datasets": registry["datasets"],
        "manifest": read_json("datasets/processed/v1/manifest.json"),
        "benchmark": read_json("benchmarks/kerabench/results/offline_results.json"),
        "tokenizer": read_json("tokenizer/eval/tokenizer_eval_results.json"),
        "tokenizer_gate": {
            "sample": read_json("verification/tokenizer-gate-sample.json"),
            "corpus": read_json("verification/tokenizer-gate-corpus.json"),
        },
        "benchmark_metrics": read_json("benchmarks/kerabench/results/metrics_report.json"),
        "nano": yaml.safe_load((ROOT / "training/configs/nano_cpt.yaml").read_text(encoding="utf-8")),
        "tasks": {
            f.stem: [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
            for f in sorted((ROOT / "benchmarks/kerabench/data").glob("*.jsonl"))
        },
    }


if __name__ == "__main__":
    TARGET.write_text(json.dumps(export(), ensure_ascii=False, default=str, indent=2) + "\n", encoding="utf-8")
