"""KeraKnowledge retrieval + grounding evaluation over the attributed Wikipedia corpus.

Embeds the corpus passages and a set of queries with multilingual-e5-small (int8
ONNX), reports top-1/top-3 retrieval and whether the expected answer is grounded
in the retrieved passage (token overlap, same rule as studio/guard.mjs).
"""
import json
import os
import re
import unicodedata

import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "Xenova/multilingual-e5-small"

QUERIES = [
    ("kera-05", "Which festival is celebrated in Kerala as a harvest festival?", "Onam"),
    ("kera-08", "What is the longest lake in India?", "Vembanad"),
    ("kera-02", "What is the capital of Kerala?", "Thiruvananthapuram"),
    ("kera-03", "Which port city of Kerala was formerly known as Cochin?", "Kochi"),
    ("kera-04", "What is Kerala's network of lagoons and canals called?", "Kerala backwaters"),
    ("kera-06", "What language is spoken in Kerala?", "Malayalam"),
    ("kera-07", "Which mountain range runs along the west coast of India?", "Western Ghats"),
    ("kera-09", "What traditional dance-drama form is native to Kerala?", "Kathakali"),
    ("kera-10", "Where is the Sabarimala hill located?", "Pathanamthitta"),
    ("kera-01", "Which state of India is Kerala?", "Kerala"),
    ("kera-11", "മലയാളം എവിടെയാണ് സംസാരിക്കുന്നത്?", "കേരളം"),
    ("kera-12", "കഥകളി ഏത് കലാരൂപമാണ്?", "കഥകളി"),
    ("kera-13", "ഇടുക്കി ജില്ലയുടെ ആസ്ഥാനം എവിടെ?", "പൈനാവ്"),
]
STOP = set("the and for with that this from are was were has have had not but you your its into than then they their them there here what which who how when where why will would can could should about after before between under over also only more most some such very just like made make does did been being is of in on to a an as at by or if it be we he she his her our no yes all any each other too".split())


def tokens(text):
    return [t for t in re.findall(r"[\u0D00-\u0D7F]+|[a-z0-9]+", unicodedata.normalize("NFC", text or "").lower()) if t not in STOP and len(t) >= 3]


def grounded(answer, context):
    ctx = tokens(context)
    ans = tokens(answer)
    return any(a == c or a in c or c in a for a in ans for c in ctx)


def load():
    path = snapshot_download(REPO, allow_patterns=["onnx/model_quantized.onnx", "tokenizer.json", "tokenizer_config.json", "config.json", "special_tokens_map.json"])
    return AutoTokenizer.from_pretrained(path), ort.InferenceSession(os.path.join(path, "onnx", "model_quantized.onnx"))


def embed(tok, sess, texts, prefix):
    batch = tok([prefix + t for t in texts], padding=True, truncation=True, max_length=512, return_tensors="np", return_token_type_ids=True)
    names = {i.name for i in sess.get_inputs()}
    out = sess.run(None, {k: v.astype(np.int64) for k, v in batch.items() if k in names})[0]
    mask = batch["attention_mask"][..., None].astype(np.float32)
    mean = (out * mask).sum(1) / np.clip(mask.sum(1), 1e-9, None)
    return mean / np.linalg.norm(mean, axis=1, keepdims=True)


def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "knowledge", "kerala-corpus.jsonl"), encoding="utf-8") if l.strip()]
    by_id = {r["id"]: r for r in rows}
    ids = [r["id"] for r in rows]
    tok, sess = load()
    P = embed(tok, sess, [r["text"] for r in rows], "passage: ")
    Q = embed(tok, sess, [q for _, q, _ in QUERIES], "query: ")
    sims = Q @ P.T
    results = []
    for i, (target, query, answer) in enumerate(QUERIES):
        order = list(np.argsort(-sims[i]))
        rank = order.index(ids.index(target)) + 1
        top = by_id[ids[order[0]]]
        results.append({"query": query, "expected": target, "rank": int(rank), "top1": top["id"], "top1_title": top["title"],
                        "answer": answer, "answer_in_corpus": any(answer.lower() in r["text"].lower() for r in rows),
                        "grounded_in_top1": grounded(answer, top["text"])})
    top1 = sum(1 for r in results if r["rank"] == 1)
    top3 = sum(1 for r in results if r["rank"] <= 3)
    summary = {"engine": "KeraRAG retrieval — multilingual-e5-small int8 ONNX over the KeraKnowledge corpus",
               "corpus": "apps/web/studio/benchmark/knowledge/kerala-corpus.jsonl (Wikipedia, CC BY-SA 4.0)",
               "passages": len(rows), "queries": len(results), "top1": top1, "top1_accuracy": round(top1 / len(results), 3),
               "top3": top3, "top3_accuracy": round(top3 / len(results), 3),
               "grounded_top1": sum(1 for r in results if r["grounded_in_top1"]),
               "answer_in_corpus": sum(1 for r in results if r["answer_in_corpus"]), "results": results}
    json.dump(summary, open(os.path.join(HERE, "results", "keraknowledge-e5-retrieval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for r in results:
        if r["rank"] != 1:
            print("MISS", r["expected"], "rank", r["rank"], "top1", r["top1"], "|", r["query"])
    print("KERAKNOWLEDGE", json.dumps({k: summary[k] for k in ("passages", "queries", "top1", "top1_accuracy", "top3", "top3_accuracy", "grounded_top1", "answer_in_corpus")}))


if __name__ == "__main__":
    main()
