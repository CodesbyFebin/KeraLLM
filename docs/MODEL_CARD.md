# Model card — implementation, not released weights

KeraLLM is the workspace brand, not an assertion that any current chat runtime loads KeraLLM-trained weights. Browser chat identifies its upstream runtime/model; imported GGUF filenames and remote gateway identifiers are not checkpoint provenance. The separate KeraCore experimental float32 engine is not a GGUF or a production chat checkpoint. The Stories-15M test is an English smoke test and neither its speed nor its output establishes Malayalam quality.

KeraLLM v0.1.0 is code; no KeraLLM-7B / 105B or fine-tuned speech weights
have been trained, evaluated, published or licensed by this change.

The blueprint identifiers are not assumed valid. The image implementation uses
the documented FLUX.2 Klein pipeline rather than an unverified FLUX.3 /
mandatory prompt-upsampler interface. Candidate model references for operator
review:

- [FLUX.2 Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) —
  official model card specifies Apache-2.0; requires suitable hardware.
- [HunyuanVideo 1.5 Diffusers pipeline](https://huggingface.co/docs/diffusers/en/api/pipelines/hunyuan_video15) —
  select a compatible text-to-video checkpoint with its own license.
- [Whisper](https://huggingface.co/openai/whisper-small) — multilingual
  ASR candidate rather than an assumed IndicConformer streaming API.
- [Transformers TTS documentation](https://huggingface.co/docs/transformers/tasks/text-to-speech) —
  choose an approved Malayalam text-to-audio checkpoint. The MMS Malayalam
  candidate has non-commercial licensing; do not assume commercial rights.
- [vLLM OpenAI server](https://docs.vllm.ai/en/latest/serving/openai_compatible_server/) —
  serve an independently approved model; its output quality is not verified.

No model accuracy, latency, memory budget, or GPU price is claimed. Verify
language coverage, safety, bias, function calling and licensing before release.
Models that require custom remote code must receive independent security review;
the supplied Transformers adapters disable trust_remote_code.
