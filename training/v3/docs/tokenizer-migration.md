# Proposed tokenizer migration

The custom 32k tokenizer is a measured density experiment, not a drop-in
replacement for a pretrained model's tokenizer. A vocabulary change requires
compatible input embeddings/output head, special IDs, chat template, and a
trained checkpoint. Keep the existing tokenizer for current browser models.

Proposed steps: freeze base checkpoint and vocabulary; map shared token strings
with verified semantics; warm-start remaining rows from compatible old token
sequences where possible; resize tied or untied output matrices correctly;
continue training with an appropriate schedule; run independent Malayalam and
English evaluation; export matching GGUF/ONNX/MLC artifacts only on a passing
quality gate. GPU costs and quality gains are not measured yet.
