"""KeraRAG retrieval evaluation: multilingual-e5-small (int8 ONNX, Xenova export).

Embeds the RAG passages and questions of the benchmark + held-out datasets with
e5's "passage: " / "query: " prefixes and reports top-1 / top-3 retrieval
accuracy (a query is correct when its own passage is retrieved first).

Usage: python eval-kerarag.py [--out results.json]
"""
import argparse, json, os
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

REPO = "Xenova/multilingual-e5-small"
HERE = os.path.dirname(os.path.abspath(__file__))

def load(repo):
    path = snapshot_download(repo, allow_patterns=["onnx/model_quantized.onnx", "tokenizer.json", "tokenizer_config.json", "config.json", "special_tokens_map.json"])
    tok = AutoTokenizer.from_pretrained(path)
    sess = ort.InferenceSession(os.path.join(path, "onnx", "model_quantized.onnx"))
    return tok, sess

def embed(tok, sess, texts, prefix):
    batch = tok([prefix + t for t in texts], padding=True, truncation=True, max_length=512, return_tensors="np", return_token_type_ids=True)
    names = {i.name for i in sess.get_inputs()}
    feeds = {k: v.astype(np.int64) for k, v in batch.items() if k in names}
    out = sess.run(None, feeds)[0]
    mask = batch["attention_mask"][..., None].astype(np.float32)
    mean = (out * mask).sum(1) / np.clip(mask.sum(1), 1e-9, None)
    return mean / np.linalg.norm(mean, axis=1, keepdims=True)

def load_rag(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        c = json.loads(line)
        if c["category"] != "rag":
            continue
        body = c["prompt"].split("\n")
        ctx = body[0].removeprefix("സന്ദർഭം: ")
        q = body[1].removeprefix("ചോദ്യം: ")
        rows.append((c["id"], ctx, q))
    return rows

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    args = ap.parse_args()
    bench = load_rag(os.path.join(HERE, "malayalam-200.jsonl"))
    held = load_rag(os.path.join(HERE, "malayalam-heldout-80.jsonl"))
    passages = [ctx for _, ctx, _ in bench + held]
    queries = [(cid, q, i) for i, (cid, _, q) in enumerate(bench + held)]
    tok, sess = load(REPO)
    P = embed(tok, sess, passages, "passage: ")
    Q = embed(tok, sess, [q for _, q, _ in queries], "query: ")
    sims = Q @ P.T
    results = []
    for row, (cid, q, target) in enumerate(queries):
        order = list(np.argsort(-sims[row]))
        rank = order.index(target) + 1
        results.append({"id": cid, "query": q, "expected_passage": target, "top1": int(order[0]), "rank": int(rank), "top1_correct": rank == 1, "top3_correct": rank <= 3})
    top1 = sum(r["top1_correct"] for r in results)
    top3 = sum(r["top3_correct"] for r in results)
    summary = {"engine": "KeraRAG retrieval — Xenova/multilingual-e5-small (onnx model_quantized)", "passages": len(passages), "queries": len(results), "top1": top1, "top1_accuracy": round(top1 / len(results), 3), "top3": top3, "top3_accuracy": round(top3 / len(results), 3), "results": results}
    if args.out:
        json.dump(summary, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for r in results:
        print(("PASS" if r["top1_correct"] else "FAIL"), r["id"], "rank", r["rank"])
    print("SUMMARY", json.dumps({k: summary[k] for k in ("passages", "queries", "top1", "top1_accuracy", "top3", "top3_accuracy")}))

if __name__ == "__main__":
    main()
