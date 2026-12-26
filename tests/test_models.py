"""Model capability registry and tokenizer-aware context budgeting."""

import unittest

from agents.context import (
    count_tokens,
    message_tokens,
    reset_tokenizer,
    tools_tokens,
    trim_conversation,
)
from agents.models import capabilities


class ModelsTests(unittest.TestCase):
    def test_registry_matches_by_model_name(self):
        import os

        os.environ["VLLM_MAX_MODEL_LEN"] = "65536"
        self.addCleanup(os.environ.pop, "VLLM_MAX_MODEL_LEN", None)
        self.assertEqual(capabilities("Qwen3-0.6B-Q4_K_M")["context"], 32768)
        self.assertTrue(capabilities("Qwen3-0.6B")["thinking"])
        self.assertEqual(capabilities("SmolLM2-135M-Instruct")["max_output"], 512)
        self.assertEqual(capabilities("Llama-3.1-8B")["tool_parser"], "llama3_json")
        unknown = capabilities("some-new-model")
        self.assertEqual((unknown["context"], unknown["max_output"], unknown["tool_parser"]), (8192, 1024, "hermes"))

    def test_registry_context_is_capped_by_the_server_limit(self):
        import os

        os.environ["VLLM_MAX_MODEL_LEN"] = "4096"
        self.addCleanup(os.environ.pop, "VLLM_MAX_MODEL_LEN", None)
        self.assertEqual(capabilities("Qwen3-0.6B")["context"], 4096)
        os.environ["VLLM_MAX_MODEL_LEN"] = "65536"
        self.assertEqual(capabilities("Qwen3-0.6B")["context"], 32768)
        self.assertEqual(capabilities("SmolLM2-135M")["context"], 8192)


class BudgetTests(unittest.TestCase):
    def tearDown(self):
        reset_tokenizer()

    def test_counts_include_message_overhead_tools_and_tool_calls(self):
        self.assertEqual(count_tokens("abc"), 1)
        self.assertEqual(message_tokens({"role": "user", "content": "abc"}), 5)
        call = {"id": "1", "type": "function", "function": {"name": "web_search", "arguments": "{}"}}
        self.assertGreater(message_tokens({"role": "assistant", "content": None, "tool_calls": [call]}), 5)
        self.assertGreater(tools_tokens([{"type": "function", "function": {"name": "web_search"}}]), 0)
        self.assertEqual(tools_tokens([]), 0)

    def test_trim_keeps_system_message_and_never_orphans_tool_results(self):
        messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "function": {"name": "x", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": "1", "content": "x" * 300},
            {"role": "user", "content": "q2"},
        ]
        trimmed = trim_conversation(messages, context_tokens=200, output_tokens=50)
        self.assertEqual(trimmed[0]["role"], "system")
        self.assertNotEqual(trimmed[1]["role"], "tool")
        self.assertEqual(trimmed[-1]["content"], "q2")

    def test_tools_and_output_reserve_budget(self):
        messages = [{"role": "system", "content": "s"}, {"role": "user", "content": "u" * 300}]
        tools = [{"type": "function", "function": {"name": "web_search", "description": "d" * 300}}]
        self.assertEqual(len(trim_conversation(messages, context_tokens=250, output_tokens=50, tools=tools)), 1)
        self.assertEqual(len(trim_conversation(messages, context_tokens=250, output_tokens=50)), 2)

    def test_exact_tokenizer_is_used_when_configured(self):
        class FakeTokenizer:
            def encode(self, text, add_special_tokens=False):
                return text.split()

        import agents.context as ctx

        ctx._tokenizer, ctx._tokenizer_loaded = FakeTokenizer(), True
        self.assertEqual(count_tokens("one two three four"), 4)
        reset_tokenizer()
        self.assertEqual(count_tokens("abc"), 1)


if __name__ == "__main__":
    unittest.main()
