"""Score KeraBench predictions. No model, no GPU, no network — just the harness.

It takes a predictions file (or a directory of per-task files) and produces
results.json plus a markdown table. That separation is deliberate: generation is
expensive and platform-specific, scoring must be reproducible on any machine.

Predictions contract
--------------------
  --predictions DIR/        DIR/<task_id>.jsonl with {"id": ..., "prediction": ...}
  --predictions FILE.jsonl  one file with {"task_id": ..., "id": ..., "prediction": ...}

A task with no prediction for an id scores 0 and is counted as missing — it never
silently leaves the denominator.

    python run_bench.py --predictions fixtures/predictions_good --out /tmp/res
    python run_bench.py --tasks tasks.yaml --list
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from metrics import score, script_purity, length_ratio  # noqa: E402


def read_jsonl(path: str) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_predictions(spec: str) -> dict[str, dict[str, str]]:
    """Return {task_id: {item_id: prediction}}."""
    out: dict[str, dict[str, str]] = {}
    if os.path.isdir(spec):
        for name in sorted(os.listdir(spec)):
            if not name.endswith(".jsonl"):
                continue
            task_id = name[: -len(".jsonl")]
            out[task_id] = {r["id"]: r.get("prediction", "") for r in read_jsonl(os.path.join(spec, name))}
        return out

    for rec in read_jsonl(spec):
        out.setdefault(rec["task_id"], {})[rec["id"]] = rec.get("prediction", "")
    return out


def evaluate_task(task: dict, preds: dict[str, str]) -> dict:
    data_path = os.path.join(HERE, task["data"])
    rows = read_jsonl(data_path)
    per_metric: dict[str, list[float]] = {m: [] for m in task.get("metrics", [])}
    missing = 0
    rows_out = []

    for row in rows:
        pred = preds.get(row["id"])
        if pred is None:
            missing += 1
            pred = ""
        item = {"id": row["id"], "prediction": pred, "reference": row["reference"]}
        for metric in task.get("metrics", []):
            value = score(pred, row["reference"], metric)
            per_metric[metric].append(value)
            item[metric] = value
        item["script_purity"] = round(script_purity(pred), 3)
        item["length_ratio"] = length_ratio(pred, row["reference"])
        rows_out.append(item)

    summary = {m: round(sum(v) / len(v), 4) if v else None for m, v in per_metric.items()}
    return {
        "task": task["id"],
        "name": task.get("name", task["id"]),
        "items": len(rows),
        "missing_predictions": missing,
        "metrics": summary,
        "mean_script_purity": round(sum(r["script_purity"] for r in rows_out) / max(len(rows_out), 1), 3),
        "rows": rows_out,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Score KeraBench predictions.")
    ap.add_argument("--tasks", default=os.path.join(HERE, "tasks.yaml"))
    ap.add_argument("--predictions", help="directory of <task>.jsonl, or one combined .jsonl")
    ap.add_argument("--only", action="append", help="limit to these task ids (repeatable)")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--list", action="store_true", help="list tasks and exit")
    ap.add_argument("--judge-prompts", help="write LLM-judge prompts for judge:true tasks to this file")
    args = ap.parse_args(argv)

    with open(args.tasks, encoding="utf-8") as fh:
        spec = yaml.safe_load(fh)

    tasks = spec.get("tasks", [])
    if args.list:
        for t in tasks:
            print(f"{t['id']:14s} {t['status']:6s} {t.get('name', '')}")
        return 0

    if not args.predictions:
        ap.error("--predictions is required (or use --list)")

    preds = load_predictions(args.predictions)
    results, not_run = [], []

    for task in tasks:
        if args.only and task["id"] not in args.only:
            continue
        if task["status"] != "ready" or not task.get("data"):
            not_run.append(
                {
                    "task": task["id"],
                    "status": task["status"],
                    "reason": "no data" if task["status"] == "todo" else "not a scored task",
                }
            )
            continue
        if task["id"] not in preds:
            not_run.append(
                {
                    "task": task["id"],
                    "status": "no predictions",
                    "reason": f"expected {task['id']}.jsonl in {args.predictions}",
                }
            )
            continue
        results.append(evaluate_task(task, preds[task["id"]]))

    os.makedirs(args.out, exist_ok=True)
    payload = {
        "suite": spec.get("name", "KeraBench"),
        "predictions": os.path.abspath(args.predictions),
        "results": results,
        "not_run": not_run,
    }
    with open(os.path.join(args.out, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)

    # ---- markdown report ----
    lines = [f"# {payload['suite']}", "", f"Predictions: `{os.path.abspath(args.predictions)}`", ""]
    if results:
        metric_names = sorted({m for r in results for m in r["metrics"]})
        head = "| task | items | missing | " + " | ".join(metric_names) + " | script purity |"
        sep = "|---|---|---|" + "---|" * len(metric_names) + "---|"
        lines += [head, sep]
        for r in results:
            cells = [
                f"{r['metrics'][m]:.3f}" if r["metrics"].get(m) is not None else "—" for m in metric_names
            ]
            lines.append(
                f"| {r['task']} | {r['items']} | {r['missing_predictions']} | "
                + " | ".join(cells)
                + f" | {r['mean_script_purity']:.2f} |"
            )
    else:
        lines.append("_No scored results: no task had predictions._")

    if not_run:
        lines += ["", "## Not run", "", "| task | status | reason |", "|---|---|---|"]
        for n in not_run:
            lines.append(f"| {n['task']} | {n['status']} | {n['reason']} |")

    report = "\n".join(lines) + "\n"
    with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)

    if args.judge_prompts:
        with open(os.path.join(HERE, "judge_prompt.md"), encoding="utf-8") as fh:
            template = fh.read()
        judged = [t for t in tasks if t.get("judge") and t["id"] in {r["task"] for r in results}]
        with open(args.judge_prompts, "w", encoding="utf-8") as fh:
            for r in results:
                if r["task"] not in {t["id"] for t in judged}:
                    continue
                for row in r["rows"]:
                    fh.write(
                        json.dumps(
                            {
                                "task": r["task"],
                                "id": row["id"],
                                "prompt": template.replace("{{question}}", "")
                                .replace("{{reference}}", row["reference"])
                                .replace("{{prediction}}", row["prediction"]),
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
        print(f"judge prompts -> {args.judge_prompts}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
