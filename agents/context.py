"""Token budgeting for the chat context.

Uses an exact Hugging Face tokenizer when KERALLM_TOKENIZER names a model id or
local path; otherwise a conservative character estimate (Malayalam is ~2-3
characters per token, so 3 is safe). Chat-template overhead, tool schemas and
tool-call payloads are counted, and the budget is recalculated before every
request (including after each tool round).
"""

import json
import os

CHARS_PER_TOKEN = int(os.getenv("CHARS_PER_TOKEN", "3"))
DEFAULT_CONTEXT_TOKENS = 8192
DEFAULT_OUTPUT_TOKENS = 1024
MESSAGE_OVERHEAD = 4
REPLY_PRIMING = 3

_tokenizer = None
_tokenizer_loaded = False


def tokenizer():
    """Optional exact tokenizer (KERALLM_TOKENIZER=org/model or a local path)."""
    global _tokenizer, _tokenizer_loaded
    if not _tokenizer_loaded:
        _tokenizer_loaded = True
        name = os.getenv("KERALLM_TOKENIZER", "").strip()
        if name:
            try:
                from transformers import AutoTokenizer

                _tokenizer = AutoTokenizer.from_pretrained(name)
            except Exception:
                _tokenizer = None
    return _tokenizer


def reset_tokenizer():
    """Forget the cached tokenizer (tests / configuration changes)."""
    global _tokenizer, _tokenizer_loaded
    _tokenizer, _tokenizer_loaded = None, False


def count_tokens(text):
    text = text or ""
    tok = tokenizer()
    if tok is not None:
        return len(tok.encode(text, add_special_tokens=False))
    return max(1, (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN)


estimate_tokens = count_tokens


def message_tokens(message):
    content = message.get("content") or ""
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)
    cost = count_tokens(content) + MESSAGE_OVERHEAD
    for call in message.get("tool_calls") or []:
        cost += count_tokens(json.dumps(call, ensure_ascii=False))
    return cost


def tools_tokens(tools):
    return count_tokens(json.dumps(tools, ensure_ascii=False)) if tools else 0


def trim_conversation(messages, *, context_tokens=DEFAULT_CONTEXT_TOKENS, output_tokens=DEFAULT_OUTPUT_TOKENS, tools=None):
    """Keep the system messages and the newest messages that fit the budget.

    Tool results are never kept without the assistant message that asked for them.
    """
    budget = context_tokens - output_tokens - tools_tokens(tools) - REPLY_PRIMING
    system = [m for m in messages if m.get("role") == "system"]
    used = sum(message_tokens(m) for m in system)
    kept = []
    for message in reversed([m for m in messages if m.get("role") != "system"]):
        cost = message_tokens(message)
        if used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()
    while kept and kept[0].get("role") == "tool":
        kept.pop(0)
    return system + kept


def trim_history(messages, prompt, *, context_tokens=DEFAULT_CONTEXT_TOKENS,
                 output_tokens=DEFAULT_OUTPUT_TOKENS, system_tokens=0):
    """Newest history messages that fit the remaining budget (prompt included)."""
    budget = context_tokens - output_tokens - system_tokens - count_tokens(prompt)
    kept, used = [], 0
    for message in reversed(messages):
        cost = count_tokens(message.get("content", ""))
        if used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()
    return kept
