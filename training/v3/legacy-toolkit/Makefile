# KeraLLM training — the whole loop from an empty folder to a scored model.
# `make test` needs no GPU, no network and no model downloads.

PY ?= python3
BUILD ?= datasets/build
REGISTRY ?= datasets/registry.yaml
CONFIG_CPT ?= training/configs/cpt_nano.yaml
CONFIG_SFT ?= training/configs/sft_nano.yaml
CORPUS ?= datasets/fixtures/sample_raw.jsonl

.PHONY: help test test-eval data validate tokenizer tokenizer-expand plan-cpt plan-sft bench generate eval ppl clean

help:
	@echo "make test              run every stage offline on fixtures (no GPU)"
	@echo "make data              build the corpus from the registry (needs --fetch sources present)"
	@echo "make validate          gate the corpus (PII, leakage, schema)"
	@echo "make tokenizer         measure fertility, train a candidate BPE"
	@echo "make tokenizer-expand  plan the Malayalam vocabulary expansion"
	@echo "make plan-cpt          print the continued-pretraining run plan"
	@echo "make plan-sft          print the SFT run plan"
	@echo "make bench             score whatever predictions are in PREDICTIONS="
	@echo "make generate          ask ENDPOINT for answers to every ready task"
	@echo "make eval              generate, then score that run"
	@echo "make ppl               perplexity of the held-out split"
	@echo "make test-eval         the offline generate->score->ppl loop test"
	@echo "make clean             remove build output"

test:
	bash scripts/self_test.sh

data:
	$(PY) datasets/pipelines/build_dataset.py --registry $(REGISTRY) --out $(BUILD) --fetch

validate:
	$(PY) datasets/validation/validate.py --build $(BUILD) --report $(BUILD)/validation.json

tokenizer:
	$(PY) tokenizer/eval_tokenizer.py --corpus $(CORPUS) --train-bpe 16000 \
		--out-tokenizer tokenizer/candidate_16k.json --report tokenizer/fertility.json

tokenizer-expand:
	$(PY) tokenizer/expand_tokenizer.py --base tokenizer/base/tokenizer.json \
		--corpus $(CORPUS) --add 16000 --report tokenizer/plan_16k.json

plan-cpt:
	$(PY) training/pretrain/cpt.py --config $(CONFIG_CPT) --dry-run

plan-sft:
	$(PY) training/sft/sft.py --config $(CONFIG_SFT) --dry-run

PREDICTIONS ?= benchmarks/kerabench/fixtures/predictions_good
ENDPOINT ?= http://127.0.0.1:8000/v1
MODEL ?= KeraLLM-Nano
PRED_OUT ?= eval/predictions/$(MODEL)

bench:
	$(PY) benchmarks/kerabench/run_bench.py --predictions $(PREDICTIONS) --out benchmarks/kerabench/results

generate:            ## ask the endpoint for answers to every ready task
	$(PY) eval/generate.py --endpoint $(ENDPOINT) --model $(MODEL) --out $(PRED_OUT)

eval: generate       ## generate, then score the same run
	$(PY) benchmarks/kerabench/run_bench.py --predictions $(PRED_OUT) --out $(PRED_OUT)/results

ppl:                 ## perplexity of the held-out split
	$(PY) eval/perplexity.py --backend api --endpoint $(ENDPOINT) --model $(MODEL) \
		--file $(BUILD)/valid.jsonl --out $(PRED_OUT)/perplexity.json

test-eval:           ## the offline loop test (fake upstream, no GPU)
	$(PY) eval/test_offline.py

clean:
	rm -rf $(BUILD) tokenizer/expanded tokenizer/candidate_*.json runs benchmarks/kerabench/results
