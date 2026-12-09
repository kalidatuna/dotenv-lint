import json
import subprocess
import sys
import unittest

from dotenv_lint.parser import parse
from dotenv_lint.rules import check, compare


class DiagnosticKeyDisplayTests(unittest.TestCase):
    def test_empty_value_warning_escapes_control_characters_in_key(self):
        key = "BAD\tKEY"
        issue = next(i for i in check(parse(key + "=\n")) if i.code == "W001")
        self.assertEqual(issue.message, repr(key) + " has an empty value")
        self.assertEqual(issue.key, key)
        self.assertNotIn("\t", issue.message)

    def test_whitespace_warning_does_not_emit_terminal_escape_sequence(self):
        key = "BAD\x1b[31mKEY"
        issue = next(i for i in check(parse(key + "=two words\n")) if i.code == "W002")
        self.assertTrue(issue.message.startswith(repr(key)))
        self.assertEqual(issue.key, key)
        self.assertNotIn("\x1b", issue.message)

    def test_comparison_messages_escape_keys_and_keep_original_fields(self):
        env_key, example_key = "EXTRA\tKEY", "MISSING\x1bKEY"
        issues = compare(parse(env_key + "=1\n"), parse(example_key + "=1\n"))
        self.assertEqual({i.key for i in issues}, {env_key, example_key})
        for issue in issues:
            self.assertTrue(issue.message.startswith(repr(issue.key)))
            self.assertTrue(issue.message.isprintable())

    def test_cli_text_is_printable_and_json_preserves_original_key(self):
        key = "BAD\x1b[31mKEY"
        data = (key + "=two words\n").encode("utf-8")
        for format_name in ("text", "json"):
            with self.subTest(format_name=format_name):
                result = subprocess.run([sys.executable, "-m", "dotenv_lint", "-",
                                         "--format", format_name], input=data, capture_output=True)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, b"")
                self.assertNotIn(b"\x1b", result.stdout)
                if format_name == "json":
                    self.assertTrue(all(i["key"] == key for i in json.loads(result.stdout)))
                else:
                    self.assertTrue(all(line.isprintable() for line in result.stdout.decode().splitlines()))
