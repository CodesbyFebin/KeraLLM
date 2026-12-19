"""Evaluate explicit held-out JSONL cases against a real configured vLLM endpoint."""

import argparse
import asyncio
import json
from collections import defaultdict
from agents.providers import complete
from training.data.pipeline import normalized, read_jsonl, write_jsonl


async def run(input_path, output):
    counts = defaultdict(lambda: [0, 0])
    results = []
    for row in read_jsonl(input_path):
        answer = await complete([{"role": "user", "content": row["prompt"]}], max_tokens=256)
        if not isinstance(answer, str):
            raise ValueError("Provider returned no text")
        passed = normalized(answer).casefold() == normalized(row["expected"]).casefold()
        name = row.get("benchmark", "exact_match")
        counts[name][0] += int(passed)
        counts[name][1] += 1
        results.append({"id": row["id"], "benchmark": name, "answer": answer, "pass": passed})
    if not results:
        raise ValueError("Empty benchmark")
    write_jsonl(results, output)
    print(
        json.dumps({k: {"passed": v[0], "total": v[1], "accuracy": v[0] / v[1]} for k, v in counts.items()})
    )
    return all(x["pass"] for x in results)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    raise SystemExit(0 if asyncio.run(run(a.input, a.output)) else 1)


if __name__ == "__main__":
    main()
