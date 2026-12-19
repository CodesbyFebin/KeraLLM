#!/usr/bin/env bash
set -euo pipefail
curl --fail-with-body --silent --show-error -H "Authorization: Bearer ${VLLM_API_KEY:?}" "${VLLM_BASE_URL:?}/models"
