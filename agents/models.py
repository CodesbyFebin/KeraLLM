"""Model capability registry: context window, output cap and tool-call parser.

Looked up by a substring of the served model name, so swapping models is a
registry entry rather than a code change. Unknown models get the safe default
(8192 context, 1024 output, hermes parser).
"""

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


def capabilities(model_name):
    name = (model_name or "").lower()
    for key, caps in MODELS.items():
        if key in name:
            return {"model": model_name, **DEFAULT, **caps}
    return {"model": model_name, **DEFAULT}
