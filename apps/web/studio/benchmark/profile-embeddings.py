"""KeraRAG embedding stage profile (multilingual-e5-small int8 ONNX).

Measures each stage separately so a timeout can be attributed:
tokenizer load, ONNX session init, one Malayalam sentence, a small mixed batch,
indexing the 30 RAG passages and embedding the 30 queries.
"""
import json, os, time
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "Xenova/multilingual-e5-small"

def embed(tok, sess, texts, prefix):
    batch = tok([prefix + t for t in texts], padding=True, truncation=True, max_length=512, return_tensors="np", return_token_type_ids=True)
    names = {i.name for i in sess.get_inputs()}
    feeds = {k: v.astype(np.int64) for k, v in batch.items() if k in names}
    out = sess.run(None, feeds)[0]
    mask = batch["attention_mask"][..., None].astype(np.float32)
    mean = (out * mask).sum(1) / np.clip(mask.sum(1), 1e-9, None)
    return mean / np.linalg.norm(mean, axis=1, keepdims=True)

def ms(t): return round((time.perf_counter() - t) * 1000)

stages = {}
t = time.perf_counter()
path = snapshot_download(REPO, allow_patterns=["onnx/model_quantized.onnx", "tokenizer.json", "tokenizer_config.json", "config.json", "special_tokens_map.json"])
stages["download_or_cache_lookup_ms"] = ms(t)
t = time.perf_counter(); tok = AutoTokenizer.from_pretrained(path); stages["tokenizer_load_ms"] = ms(t)
t = time.perf_counter(); sess = ort.InferenceSession(os.path.join(path, "onnx", "model_quantized.onnx")); stages["session_init_ms"] = ms(t)
t = time.perf_counter(); embed(tok, sess, ["കേരളത്തിന്റെ തലസ്ഥാനം തിരുവനന്തപുരമാണ്."], "passage: "); stages["single_malayalam_embed_ms"] = ms(t)
mixed = ["The capital of Kerala is Thiruvananthapuram.", "കേരളത്തിലെ ഏറ്റവും വലിയ ജില്ല ഇടുക്കിയാണ്.", "The Sabarimala temple is in Pathanamthitta district.", "ഓണം ചിങ്ങമാസത്തിലാണ്.", "The Periyar is the longest river in Kerala.", "മലയാളം ദ്രാവിഡ ഭാഷാകുടുംബത്തിൽ പെടുന്നു.", "The Vembanad lake is the longest lake in India.", "തൃശ്ശൂർ പൂരം തൃശ്ശൂർ ജില്ലയിൽ നടക്കുന്നു."]
t = time.perf_counter(); embed(tok, sess, mixed, "passage: "); stages["batch_of_8_embed_ms"] = ms(t)

def rag(path_):
    rows = []
    for line in open(path_, encoding="utf-8"):
        if line.strip():
            c = json.loads(line)
            if c["category"] == "rag":
                b = c["prompt"].split("\n"); rows.append((b[0].removeprefix("സന്ദർഭം: "), b[1].removeprefix("ചോദ്യം: ")))
    return rows
pairs = rag(os.path.join(HERE, "malayalam-200.jsonl")) + rag(os.path.join(HERE, "malayalam-heldout-80.jsonl"))
t = time.perf_counter(); P = embed(tok, sess, [p for p, _ in pairs], "passage: "); stages["index_30_passages_ms"] = ms(t)
t = time.perf_counter(); Q = embed(tok, sess, [q for _, q in pairs], "query: "); stages["embed_30_queries_ms"] = ms(t)
t = time.perf_counter(); _ = Q @ P.T; stages["cosine_30x30_ms"] = ms(t)
print(json.dumps(stages, indent=2))
if len(os.sys.argv) > 1:
    json.dump({"model": REPO, "stages_ms": stages}, open(os.sys.argv[1], "w"), indent=2)
