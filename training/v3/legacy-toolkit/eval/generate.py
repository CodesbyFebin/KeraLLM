"""Generate KeraBench predictions from any OpenAI-compatible endpoint.

This is the half the scoring harness deliberately does not do: talking to a model.
Works against vLLM, Ollama, llama.cpp server, TGI or a hosted API, because they all
speak /v1/chat/completions.

    # vLLM serving the KeraLLM checkpoint
    python eval/generate.py --endpoint http://127.0.0.1:8000/v1 --model KeraLLM-Nano

    # then score it
    python benchmarks/kerabench/run_bench.py --predictions eval/predictions/<run>

Design notes:
  * resumable — re-running skips ids already in the output file, so a dropped
    connection costs you one item, not the whole run
  * concurrent but bounded — vLLM batches; you do not need 64 sockets to fill it
  * writes latency and token usage next to every prediction, because "the model
    scored 0.62" without a latency number is half a result
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib import error, request

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "benchmarks", "kerabench"))

DEFAULT_SYSTEM = (
    "You are KeraLLM, a Malayalam-first assistant. Answer in Malayalam script when "
    "the question is in Malayalam, and mirror the user's code-switching. "
    "Answer briefly: one or two sentences, no preamble."
)


def read_jsonl(path: str) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: str, rows) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def chat(
    endpoint: str,
    model: str,
    messages: list[dict],
    api_key: str = "",
    temperature: float = 0.0,
    max_tokens: int = 256,
    timeout: int = 120,
) -> dict:
    """One non-streaming completion. Returns the parsed JSON body."""
    url = endpoint.rstrip("/") + "/chat/completions"
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = request.Request(url, data=payload, headers=headers, method="POST")
    with request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def one_item(
    endpoint: str,
    model: str,
    system: str,
    row: dict,
    api_key: str,
    temperature: float,
    max_tokens: int,
    retries: int,
) -> dict:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": row["prompt"]}]
    started = time.time()
    last_error = None
    for attempt in range(retries + 1):
        try:
            body = chat(endpoint, model, messages, api_key, temperature, max_tokens)
            choice = (body.get("choices") or [{}])[0]
            text = (choice.get("message") or {}).get("content", "") or ""
            usage = body.get("usage") or {}
            return {
                "id": row["id"],
                "prediction": text.strip(),
                "latency_ms": int((time.time() - started) * 1000),
                "completion_tokens": usage.get("completion_tokens"),
                "prompt_tokens": usage.get("prompt_tokens"),
                "attempts": attempt + 1,
            }
        except (error.HTTPError, error.URLError, TimeoutError, OSError, ValueError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(min(2**attempt, 8))
    return {
        "id": row["id"],
        "prediction": "",
        "error": last_error,
        "latency_ms": int((time.time() - started) * 1000),
        "attempts": retries + 1,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate KeraBench predictions.")
    ap.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", default=os.path.join(ROOT, "benchmarks", "kerabench", "tasks.yaml"))
    ap.add_argument("--only", action="append", help="task ids (repeatable); default: all ready tasks")
    ap.add_argument("--out", help="output dir (default eval/predictions/<model>-<timestamp>)")
    ap.add_argument("--limit", type=int, help="max items per task")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--system", default=DEFAULT_SYSTEM)
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    with open(args.tasks, encoding="utf-8") as fh:
        spec = yaml.safe_load(fh)

    wanted = set(args.only or [])
    selected = [
        t
        for t in spec.get("tasks", [])
        if t.get("status") == "ready" and t.get("data") and (not wanted or t["id"] in wanted)
    ]
    if not selected:
        print("no ready tasks with data — nothing to generate", file=sys.stderr)
        return 2

    out_dir = args.out or os.path.join(
        HERE, "predictions", f"{args.model.replace('/', '_')}-{time.strftime('%Y%m%d-%H%M')}"
    )
    api_key = os.environ.get(args.api_key_env, "")

    total_items = 0
    plan = []
    for task in selected:
        data_path = os.path.join(ROOT, "benchmarks", "kerabench", task["data"])
        rows = read_jsonl(data_path)
        if args.limit:
            rows = rows[: args.limit]
        plan.append((task, rows))
        total_items += len(rows)

    print(f"endpoint  {args.endpoint}")
    print(f"model     {args.model}")
    print(f"out       {out_dir}")
    print(f"tasks     {', '.join(t['id'] for t, _ in plan)}  ({total_items} items)")
    if args.dry_run:
        for task, rows in plan:
            print(f"  {task['id']:14s} {len(rows):4d} items  metrics={','.join(task.get('metrics', []))}")
        print("\ndry run — nothing sent")
        return 0

    os.makedirs(out_dir, exist_ok=True)
    failures = 0

    for task, rows in plan:
        out_path = os.path.join(out_dir, f"{task['id']}.jsonl")
        done = {}
        if os.path.exists(out_path):
            for rec in read_jsonl(out_path):
                if rec.get("prediction"):
                    done[rec["id"]] = rec
            if done:
                print(f"\n{task['id']}: resuming, {len(done)} already generated")

        pending = [r for r in rows if r["id"] not in done]
        print(f"\n{task['id']}: {len(pending)} to generate ({len(rows) - len(pending)} cached)")

        results = list(done.values())
        started = time.time()
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            futures = {
                pool.submit(
                    one_item,
                    args.endpoint,
                    args.model,
                    args.system,
                    row,
                    api_key,
                    args.temperature,
                    args.max_tokens,
                    args.retries,
                ): row
                for row in pending
            }
            for i, future in enumerate(as_completed(futures), 1):
                rec = future.result()
                results.append(rec)
                if rec.get("error"):
                    failures += 1
                write_jsonl(out_path, results)  # crash-safe: rewrite each time
                if i % 10 == 0 or i == len(pending):
                    print(
                        f"  {i}/{len(pending)}  {rec['latency_ms']} ms  "
                        f"{(rec.get('prediction') or '')[:40]!r}"
                    )

        elapsed = time.time() - started
        ok = [r for r in results if r.get("prediction")]
        latencies = sorted(r["latency_ms"] for r in ok if r.get("latency_ms"))
        summary = {
            "task": task["id"],
            "items": len(results),
            "generated": len(ok),
            "errors": len(results) - len(ok),
            "elapsed_s": round(elapsed, 1),
            "p50_latency_ms": latencies[len(latencies) // 2] if latencies else None,
            "p95_latency_ms": latencies[int(len(latencies) * 0.95)] if latencies else None,
        }
        with open(os.path.join(out_dir, f"{task['id']}.summary.json"), "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        print(
            f"  {task['id']}: {summary['generated']}/{summary['items']} ok, "
            f"p50 {summary['p50_latency_ms']} ms, {summary['elapsed_s']} s"
        )

    print(f"\npredictions -> {out_dir}")
    print(f"score them:  python benchmarks/kerabench/run_bench.py --predictions {out_dir}")
    if failures:
        print(f"{failures} item(s) failed — re-run to retry only those", file=sys.stderr)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
