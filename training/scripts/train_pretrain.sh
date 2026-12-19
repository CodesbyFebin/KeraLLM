#!/usr/bin/env bash
set -euo pipefail
exec python -m training.models.train --stage pretrain "$@"
