import unittest

from agents.context import DEFAULT_OUTPUT_TOKENS, estimate_tokens, trim_history


class ContextTests(unittest.TestCase):
    def test_estimate_tokens_is_conservative_for_malayalam(self):
        self.assertEqual(estimate_tokens(""), 1)
        self.assertEqual(estimate_tokens("abc"), 1)
        self.assertEqual(estimate_tokens("a" * 300), 100)
        self.assertGreaterEqual(estimate_tokens("മലയാളം" * 100), 200)

    def test_trim_history_keeps_the_newest_messages_that_fit(self):
        messages = [{"role": "user", "content": "x" * 3000} for _ in range(10)]  # 1000 tokens each
        kept = trim_history(messages, "hi", context_tokens=4000, output_tokens=1000)
        self.assertEqual(len(kept), 2)
        self.assertIs(kept[-1], messages[-1])

    def test_a_very_long_prompt_leaves_no_history(self):
        self.assertEqual(trim_history([{"role": "user", "content": "x"}], "p" * 30000), [])

    def test_output_budget_is_reserved(self):
        messages = [{"role": "user", "content": "x" * 300}]  # 100 tokens
        self.assertEqual(len(trim_history(messages, "q", context_tokens=200, output_tokens=100)), 0)
        self.assertEqual(len(trim_history(messages, "q", context_tokens=200, output_tokens=DEFAULT_OUTPUT_TOKENS)), 0)
        self.assertEqual(len(trim_history(messages, "q", context_tokens=8192)), 1)


if __name__ == "__main__":
    unittest.main()
