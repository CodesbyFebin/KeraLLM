"""Model capability registry: context window, output cap and tool-call parser.

Looked up by a substring of the served model name, so swapping models is a
registry entry rather than a code change. Unknown models get the safe default
(8192 context, 1024 output, hermes parser).
"""

import os

DEFAULT = {"context": 8192, "max_output": 1024, "tool_parser": "hermes", "thinking": False}

MODELS = {
    "qwen3": {"context": 32768, "max_output": 1024, "tool_parser": "hermes", "thinking": True},
    "qwen2.5": {"context": 32768, "max_output": 1024, "tool_parser": "hermes"},
    "qwen2": {"context": 32768, "max_output": 1024, "tool_parser": "hermes"},
    "smollm2": {"context": 8192, "max_output": 512, "tool_parser": "hermes"},
    "gemma": {"context": 8192, "max_output": 1024, "tool_parser": "hermes"},
    "llama-3": {"context": 8192, "max_output": 1024, "tool_parser": "llama3_json"},
    "mistral": {"context": 32768, "max_output": 1024, "tool_parser": "mistral"},
    "sarvam": {"context": 8192, "max_output": 1024, "tool_parser": "hermes"},
}


def server_context():
    """The vLLM server's actual window (--max-model-len / VLLM_MAX_MODEL_LEN)."""
    try:
        return int(os.getenv("VLLM_MAX_MODEL_LEN", "8192"))
    except ValueError:
        return 8192


def capabilities(model_name):
    """Registry entry, capped by the vLLM server's configured context window."""
    name = (model_name or "").lower()
    caps = dict(DEFAULT)
    for key, entry in MODELS.items():
        if key in name:
            caps.update(entry)
            break
    caps["context"] = min(caps["context"], server_context())
    return {"model": model_name, **caps}


def remote_context(url, key="", timeout=5.0):
    """Ask a vLLM server for its actual max_model_len (OpenAI-compatible /models).

    Returns None when the server is unreachable or does not report the field.
    """
    if not url:
        return None
    import httpx

    try:
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        with httpx.Client(trust_env=False, timeout=timeout) as c:
            r = c.get(url.rstrip("/") + "/models", headers=headers)
            r.raise_for_status()
            data = r.json()
    except Exception:
        return None
    models = data.get("data", []) if isinstance(data, dict) else []
    for model in models:
        if isinstance(model, dict) and isinstance(model.get("max_model_len"), int):
            return model["max_model_len"]
    return None
