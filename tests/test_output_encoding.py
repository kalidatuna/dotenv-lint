import json
import os
import subprocess
import sys
import unittest


class OutputEncodingTests(unittest.TestCase):
    def run_cli(self, text, *options, encoding="ascii"):
        env = dict(os.environ, PYTHONIOENCODING=encoding + ":strict")
        return subprocess.run([sys.executable, "-m", "dotenv_lint", "-", *options],
                              input=text.encode("utf-8"), capture_output=True, env=env)

    def assert_output_error(self, result):
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"output encoding", result.stderr)
        self.assertIn(b"--format json", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertNotIn(b"input is not valid UTF-8", result.stderr)

    def test_unrepresentable_key_reports_an_output_error(self):
        self.assert_output_error(self.run_cli("é=1\n"))

    def test_unicode_diagnostic_filename_is_handled_in_text_and_github_modes(self):
        for format_name in ("text", "github"):
            with self.subTest(format_name=format_name):
                result = self.run_cli("A=1\nA=2\n", "--stdin-filename", "配置/.env", "-f", format_name)
                self.assert_output_error(result)

    def test_json_formats_preserve_unicode_even_on_ascii_stdout(self):
        for format_name in ("json", "jsonl"):
            with self.subTest(format_name=format_name):
                result = self.run_cli("é=1\n", "--stdin-filename", "配置/.env", "-f", format_name)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, b"")
                decoded = json.loads(result.stdout.decode("ascii"))
                issue = decoded[0] if format_name == "json" else decoded
                self.assertEqual(issue["key"], "é")
                self.assertEqual(issue["file"], "配置/.env")

    def test_quiet_mode_keeps_lint_status_and_does_not_emit_unicode(self):
        result = self.run_cli("é=1\n", "--quiet")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", b""))

    def test_utf8_stdout_keeps_normal_unicode_diagnostics(self):
        result = self.run_cli("é=1\n", encoding="utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, b"")
        self.assertIn("é".encode("utf-8"), result.stdout)

    def test_unicode_values_are_valid_and_never_need_diagnostic_encoding(self):
        result = self.run_cli('NAME="ქართული"\n')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
