import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv_lint.cli import main


class EncodingErrorSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bad = self.root / "invalid.env"
        self.bad.write_bytes(b"TOKEN=private-test-value\xff\n")

    def test_batch_names_failed_file_without_partial_report_or_values(self):
        good = self.root / "good.env"
        good.write_text("A=1\nA=2\n", encoding="utf-8")
        errors, output = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(errors), contextlib.redirect_stdout(output):
            code = main([str(good), str(self.bad), "--format", "json"])
        self.assertEqual(code, 2)
        self.assertIn(ascii(str(self.bad)), errors.getvalue())
        self.assertNotIn(str(good), errors.getvalue())
        self.assertNotIn("private-test-value", errors.getvalue())
        self.assertEqual(output.getvalue(), "")

    def test_example_error_names_template_before_reading_input(self):
        missing = self.root / "missing.env"
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main([str(missing), "--example", str(self.bad)])
        self.assertEqual(code, 2)
        self.assertIn(ascii(str(self.bad)), errors.getvalue())
        self.assertNotIn(str(missing), errors.getvalue())

    def test_invalid_stdin_is_identified_for_input_and_example(self):
        for options in (["-"], [str(self.root / "missing.env"), "--example", "-"]):
            with self.subTest(options=options), io.TextIOWrapper(io.BytesIO(b"A=\xff\n")) as stream:
                errors, output = io.StringIO(), io.StringIO()
                with patch("sys.stdin", stream), contextlib.redirect_stderr(errors), \
                        contextlib.redirect_stdout(output):
                    code = main(options)
                self.assertEqual(code, 2)
                self.assertIn("'-': input is not valid UTF-8", errors.getvalue())
                self.assertEqual(output.getvalue(), "")

    def test_unicode_filename_is_reported_with_ascii_safe_escaping(self):
        bad = self.root / "café.env"
        bad.write_bytes(b"A=\xff\n")
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            self.assertEqual(main([str(bad)]), 2)
        self.assertIn(ascii(str(bad)), errors.getvalue())
        self.assertTrue(errors.getvalue().isascii())
