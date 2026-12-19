#!/usr/bin/env bash
set -euo pipefail
# Trainer already exports safetensors; verify before publishing or packaging.
: "${1:?pass output checkpoint directory}"
python - "$1" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
assert (p/"config.json").is_file()
assert list(p.glob("*.safetensors")), "No safetensors found"
print("Checkpoint export verified:", p)
PY
