#!/usr/bin/env bash
set -euo pipefail
: "${MODEL_PATH:?Set MODEL_PATH to an approved checkpoint}"
: "${VLLM_API_KEY:?Set inference API key}"
exec vllm serve "$MODEL_PATH" --served-model-name "${VLLM_MODEL_NAME:?Set served model name}" --api-key "$VLLM_API_KEY" --max-model-len "${MAX_MODEL_LEN:-8192}" --host 0.0.0.0 "$@"
