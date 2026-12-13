import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv_lint.cli import main


class DiagnosticFilenameDisplayTests(unittest.TestCase):
    def run_stdin(self, name, format_name="text"):
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO("A=1\nA=2\n")), contextlib.redirect_stdout(output):
            code = main(["-", "--stdin-filename", name, "--format", format_name])
        return code, output.getvalue()

    def test_text_stdin_labels_cannot_insert_extra_lines_or_terminal_controls(self):
        for name in ("config\nextra.env", "config\tfile.env", "config\x1b[31m.env"):
            with self.subTest(name=name):
                code, output = self.run_stdin(name)
                self.assertEqual(code, 1)
                self.assertTrue(output.startswith(repr(name) + ":2: E003"))
                self.assertEqual(len(output.splitlines()), 1)
                self.assertNotIn("\x1b", output)

    @unittest.skipIf(os.name == "nt", "control characters are invalid in Windows filenames")
    def test_physical_input_filename_is_escaped_in_text_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config\nextra.env"
            path.write_text("A=1\nA=2\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(path)]), 1)
            self.assertTrue(output.getvalue().startswith(repr(str(path)) + ":2: E003"))
            self.assertEqual(len(output.getvalue().splitlines()), 1)

    @unittest.skipIf(os.name == "nt", "control characters are invalid in Windows filenames")
    def test_invalid_example_filename_is_escaped_on_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example\nextra.env"
            path.write_text("BROKEN", encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(main(["missing.env", "--example", str(path)]), 2)
            self.assertTrue(errors.getvalue().startswith(repr(str(path)) + ":1: E001"))
            self.assertEqual(len(errors.getvalue().splitlines()), 1)

    def test_io_error_filename_is_escaped_on_stderr(self):
        name = "missing\nextra\x1b.env"
        error = FileNotFoundError(2, "No such file or directory", name)
        errors = io.StringIO()
        with patch("dotenv_lint.cli._read", side_effect=error), contextlib.redirect_stderr(errors):
            self.assertEqual(main([name]), 2)
        self.assertIn(repr(name), errors.getvalue())
        self.assertNotIn("\x1b", errors.getvalue())
        self.assertEqual(len(errors.getvalue().splitlines()), 1)

    def test_json_formats_keep_original_filename_fields(self):
        name = "config\nextra\x1b.env"
        for format_name in ("json", "jsonl"):
            with self.subTest(format_name=format_name):
                code, output = self.run_stdin(name, format_name)
                self.assertEqual(code, 1)
                records = json.loads(output) if format_name == "json" else [json.loads(output)]
                self.assertEqual(records[0]["file"], name)

    def test_ordinary_unicode_labels_keep_existing_text_format(self):
        code, output = self.run_stdin("配置.env")
        self.assertEqual(code, 1)
        self.assertTrue(output.startswith("配置.env:2: E003"))
