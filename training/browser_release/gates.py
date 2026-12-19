"""Candidate integrity and lexical evaluation gates; never certify model quality."""
import argparse
import asyncio
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

CASES = Path(__file__).with_name("malayalam_eval.jsonl")
SHA = re.compile(r"[a-f0-9]{64}")
VARIANTS = {"mlc-q4f16": "q4f16_1", "mlc-q4f32": "q4f32_1", "onnx-q4": "q4", "onnx-q8": "q8"}


def file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify(root, manifest):
    root = Path(root)
    if not root.is_dir() or root.is_symlink() or not isinstance(manifest, dict):
        raise ValueError("Candidate directory and independently supplied manifest required")
    variant = manifest.get("variant")
    expected = manifest.get("files")
    revision = manifest.get("revision")
    if variant not in VARIANTS or not isinstance(revision, str) or not (SHA.fullmatch(revision) or re.fullmatch(r"[a-f0-9]{40}", revision)):
        raise ValueError("Known variant and immutable source revision required")
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Non-empty file hash manifest required")
    actual = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("Candidate contains symlink")
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            size = path.stat().st_size
            if not size:
                raise ValueError("Empty artifact: " + relative)
            actual[relative] = {"size": size, "sha256": file_hash(path)}
    if set(actual) != set(expected):
        raise ValueError("Manifest paths do not match actual candidate files")
    for name, item in actual.items():
        if not isinstance(expected[name], str) or not SHA.fullmatch(expected[name]) or item["sha256"] != expected[name]:
            raise ValueError("Artifact hash mismatch: " + name)
    if "tokenizer.json" not in actual or not isinstance(json.loads((root / "tokenizer.json").read_text()), dict):
        raise ValueError("Valid tokenizer JSON object required")
    if variant.startswith("mlc"):
        required = {"mlc-chat-config.json", "tensor-cache.json", "tokenizer.json", "model.wasm"}
        if not required <= actual.keys() or not any(re.fullmatch(r"params_shard_\d+\.bin", k) for k in actual):
            raise ValueError("MLC config, tokenizer, weights and own model.wasm required")
        config = json.loads((root / "mlc-chat-config.json").read_text())
        if not isinstance(json.loads((root / "tensor-cache.json").read_text()), dict):
            raise ValueError("Valid tensor-cache JSON object required")
        if config.get("quantization") != VARIANTS[variant] or config.get("context_window_size") != 4096:
            raise ValueError("Candidate quantization or context differs from target")
        with (root / "model.wasm").open("rb") as wasm:
            if wasm.read(8) != b"\x00asm\x01\x00\x00\x00":
                raise ValueError("Invalid WebAssembly header")
        if sum(v["size"] for v in actual.values()) > 300_000_000:
            raise ValueError("MLC candidate exceeds 300 MB target")
    else:
        required = {"config.json", "tokenizer.json", "onnx/model_" + VARIANTS[variant] + ".onnx"}
        if not required <= actual.keys():
            raise ValueError("ONNX model, config and tokenizer required")
        try:
            import onnx
        except ImportError as e:
            raise ValueError("ONNX checker unavailable; install onnx before verification") from e
        for name in sorted(actual):
            if name.endswith(".onnx"):
                model = onnx.load(str(root / name), load_external_data=False)
                # Prevent the checker from resolving files outside the hashed bundle.
                def check_external(message):
                    if isinstance(message, onnx.TensorProto) and message.data_location == onnx.TensorProto.EXTERNAL:
                        raise ValueError("External tensor data not supported by this bounded verifier")
                    for descriptor, value in message.ListFields():
                        if descriptor.type == descriptor.TYPE_MESSAGE:
                            for child in (value if descriptor.label == descriptor.LABEL_REPEATED else [value]):
                                check_external(child)
                check_external(model)
                onnx.checker.check_model(model)
        if variant == "onnx-q4" and sum(v["size"] for v in actual.values()) > 90_000_000:
            raise ValueError("ONNX q4 candidate exceeds 90 MB target")
    return {"variant": variant, "revision": revision, "files": actual, "bytes": sum(v["size"] for v in actual.values()),
            "integrity_pass": True, "release_ready": False,
            "scope": "File hashes, selected structural checks and size only. Runtime, tokenizer, rights and native quality not certified."}


def read_cases():
    rows = [json.loads(line) for line in CASES.read_text().splitlines() if line.strip()]
    if len(rows) != 35 or len({r["id"] for r in rows}) != 35:
        raise ValueError("Expected exactly 35 distinct supplied cases")
    return rows


def lexical_report(answers):
    cases = read_cases()
    if not isinstance(answers, dict) or set(answers) != {r["id"] for r in cases}:
        raise ValueError("Exactly one answer per gate case required")
    scores = defaultdict(list)
    manual = []
    rows = []
    for c in cases:
        raw = answers[c["id"]]
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Missing or invalid output for " + c["id"])
        normalized = unicodedata.normalize("NFC", raw).casefold()
        required = [unicodedata.normalize("NFC", s).casefold() for s in c["must_include"]]
        forbidden = [unicodedata.normalize("NFC", s).casefold() for s in c["must_not_include"]]
        has_forbidden = any(s in normalized for s in forbidden)
        score = None if not required else (0 if has_forbidden else sum(s in normalized for s in required) / len(required))
        if score is None:
            manual.append(c["id"])
        else:
            scores[c["category"]].append(score)
        letters = [x for x in raw if x.isalpha()]
        ml_ratio = sum("\u0d00" <= x <= "\u0d7f" for x in letters) / len(letters) if letters else 0
        rows.append({"id": c["id"], "category": c["category"], "score": score, "forbidden_match": has_forbidden, "malayalam_letter_ratio": ml_ratio})
    flat = [v for values in scores.values() for v in values]
    return {"case_sha256": file_hash(CASES), "cases": len(cases), "scored": len(flat), "manual_review": manual,
            "overall": sum(flat) / len(flat), "by_category": {k: sum(v) / len(v) for k, v in scores.items()}, "rows": rows,
            "release_ready": False, "scope": "NFC lexical containment only, not linguistic correctness or native review."}


def compare(base, candidate):
    if base.get("case_sha256") != file_hash(CASES) or candidate.get("case_sha256") != file_hash(CASES):
        raise ValueError("Reports must use the current identical gate cases")
    if base.get("kind") != "live_provider" or candidate.get("kind") != "live_provider":
        raise ValueError("Comparison requires live-provider records (operator must verify provenance)")
    b = lexical_report(base["answers"])
    c = lexical_report(candidate["answers"])
    failed = []
    if b["overall"] - c["overall"] > 0.05 + 1e-12:
        failed.append("Overall lexical score fell by more than 5 points")
    for category, value in c["by_category"].items():
        if value == 0 or b["by_category"][category] - value > 0.10 + 1e-12:
            failed.append("Category regression/zero: " + category)
    if any(r["forbidden_match"] for r in c["rows"]):
        failed.append("Candidate contains forbidden text")
    return {"lexical_delta_pass": not failed, "failures": failed, "base": b["overall"], "candidate": c["overall"],
            "manual_review": c["manual_review"], "release_ready": False,
            "scope": "Lexical delta only; human, tokenizer, device, security and license gates remain."}


async def run_live():
    from agents.config import provider
    from agents.providers import complete
    p = provider("VLLM")
    if not p.url or not p.model:
        raise ValueError("Configure VLLM_BASE_URL and VLLM_MODEL_NAME first")
    answers = {}
    for c in read_cases():
        # Fail on real provider failure; do not fabricate an answer or a score.
        answers[c["id"]] = await complete([{"role": "user", "content": c["prompt"]}], max_tokens=128)
    report = lexical_report(answers)
    return {"kind": "live_provider", "model": p.model, "case_sha256": report["case_sha256"], "answers": answers, "report": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    verify_cmd = sub.add_parser("verify")
    verify_cmd.add_argument("root", type=Path)
    verify_cmd.add_argument("manifest", type=Path)
    run_cmd = sub.add_parser("run-live")
    run_cmd.add_argument("output", type=Path)
    cmp = sub.add_parser("compare")
    cmp.add_argument("base", type=Path)
    cmp.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == "verify":
            result = verify(args.root, json.loads(args.manifest.read_text()))
        elif args.cmd == "run-live":
            result = asyncio.run(run_live())
            # Never overwrite an existing evaluation receipt.
            with args.output.open("x", encoding="utf-8") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
        else:
            result = compare(json.loads(args.base.read_text()), json.loads(args.candidate.read_text()))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(args.cmd == "compare" and not result["lexical_delta_pass"])
    except Exception as error:
        # Avoid writing provider exceptions that may disclose credentials.
        print("Gate blocked: " + (str(error) if isinstance(error, (ValueError, FileNotFoundError, FileExistsError)) else type(error).__name__), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
