import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv_lint.cli import main


class EmptyExamplePathTests(unittest.TestCase):
    def test_empty_example_path_is_rejected_before_reading_input(self):
        errors = io.StringIO()
        with patch("dotenv_lint.cli._read", return_value="A=1\n") as read:
            with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as error:
                main(["-", "--example", ""])
        self.assertEqual(error.exception.code, 2)
        self.assertIn("--example requires a nonempty path", errors.getvalue())
        read.assert_not_called()

    def test_module_does_not_report_success_or_json_for_empty_example_path(self):
        result = subprocess.run([sys.executable, "-m", "dotenv_lint", "-", "--example=",
                                 "--format", "json"], input=b"A=1\n", capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"--example requires a nonempty path", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_quiet_and_rule_filters_cannot_hide_empty_example_path(self):
        for options in (["--quiet"], ["--select", "W001"], ["--ignore", "E004"]):
            with self.subTest(options=options), patch("dotenv_lint.cli._read", return_value="A=1\n") as read:
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    main(["-", "--example", "", *options])
                self.assertEqual(error.exception.code, 2)
                read.assert_not_called()

    def test_empty_template_contents_are_still_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            example = Path(directory) / "example.env"
            example.write_text("", encoding="utf-8")
            output = io.StringIO()
            with patch("sys.stdin", io.StringIO("A=1\n")), contextlib.redirect_stdout(output):
                code = main(["-", "--example", str(example)])
            self.assertEqual(code, 0)
            self.assertIn("W003", output.getvalue())
