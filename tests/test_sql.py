import unittest

from agents.sql import postgres_placeholders


class PlaceholderTests(unittest.TestCase):
    def test_placeholders_become_percent_s(self):
        self.assertEqual(
            postgres_placeholders("SELECT * FROM t WHERE a=? AND b=?"),
            "SELECT * FROM t WHERE a=%s AND b=%s",
        )

    def test_literal_question_mark_is_untouched(self):
        self.assertEqual(
            postgres_placeholders("SELECT '?' AS q, ? AS v"),
            "SELECT '?' AS q, %s AS v",
        )

    def test_escaped_quote_inside_literal(self):
        self.assertEqual(
            postgres_placeholders("SELECT 'it''s ?' , ?"),
            "SELECT 'it''s ?' , %s",
        )

    def test_quoted_identifier_is_untouched(self):
        self.assertEqual(
            postgres_placeholders('SELECT "a?b" FROM t WHERE x=?'),
            'SELECT "a?b" FROM t WHERE x=%s',
        )

    def test_line_and_block_comments_are_untouched(self):
        self.assertEqual(
            postgres_placeholders("SELECT 1 -- why?\nWHERE a=?"),
            "SELECT 1 -- why?\nWHERE a=%s",
        )
        self.assertEqual(
            postgres_placeholders("SELECT /* ? */ a FROM t WHERE b=?"),
            "SELECT /* ? */ a FROM t WHERE b=%s",
        )

    def test_dollar_quoted_body_is_untouched(self):
        self.assertEqual(
            postgres_placeholders("SELECT $$?$$, $tag$?$tag$, ?"),
            "SELECT $$?$$, $tag$?$tag$, %s",
        )

    def test_literal_percent_is_doubled_for_postgres(self):
        self.assertEqual(
            postgres_placeholders("SELECT '100%' AS p, ?"),
            "SELECT '100%%' AS p, %s",
        )

    def test_no_placeholders_is_identity_for_sqlite_style_text(self):
        sql = "SELECT 1"
        self.assertEqual(postgres_placeholders(sql), sql)


if __name__ == "__main__":
    unittest.main()
