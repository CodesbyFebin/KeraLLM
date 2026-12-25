"""Token-budgeted chat history trimming.

A fixed message count (the old last-20 rule) lets long Malayalam messages
overflow the model context. This keeps the newest messages that fit a token
budget, with a conservative character-based estimate (Malayalam is ~2-3
characters per token; 3 is a safe default).
"""

CHARS_PER_TOKEN = 3
DEFAULT_CONTEXT_TOKENS = 8192
DEFAULT_OUTPUT_TOKENS = 1024


def estimate_tokens(text):
    return max(1, (len(text or "") + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN)


def trim_history(messages, prompt, *, context_tokens=DEFAULT_CONTEXT_TOKENS,
                 output_tokens=DEFAULT_OUTPUT_TOKENS, system_tokens=0):
    """Return the newest history messages that fit the remaining token budget."""
    budget = context_tokens - output_tokens - system_tokens - estimate_tokens(prompt)
    kept, used = [], 0
    for message in reversed(messages):
        cost = estimate_tokens(message.get("content", ""))
        if used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()
    return kept
