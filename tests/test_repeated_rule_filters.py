import contextlib
import io
import json
import unittest
from unittest.mock import patch

from dotenv_lint.cli import main


class RepeatedRuleFilterTests(unittest.TestCase):
    def run_cli(self, *options):
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO("A=\nA=2\n")), contextlib.redirect_stdout(output):
            code = main(["-", *options])
        return code, output.getvalue()

    def test_repeated_ignores_combine_and_control_strict_status(self):
        self.assertEqual(self.run_cli("--ignore", "W001", "--ignore", "E003", "--strict"),
                         (0, ""))

    def test_repeated_selections_combine(self):
        code, output = self.run_cli("--select", "W001", "--select", "E003", "-f", "json")
        self.assertEqual(code, 1)
        self.assertEqual([issue["code"] for issue in json.loads(output)], ["W001", "E003"])

    def test_lists_case_and_duplicate_codes_work_across_occurrences(self):
        code, output = self.run_cli("--select", " e003, w001 ", "--select", "W001",
                                    "--select", "E003", "-f", "jsonl")
        self.assertEqual(code, 1)
        self.assertEqual([json.loads(line)["code"] for line in output.splitlines()],
                         ["W001", "E003"])

    def test_ignores_win_independently_of_option_order(self):
        selected = ["--select", "W001", "--select", "E003"]
        ignored = ["--ignore", "W001", "--ignore", "E003"]
        for options in (selected + ignored, ignored + selected):
            with self.subTest(options=options):
                self.assertEqual(self.run_cli(*options, "--strict"), (0, ""))

    def test_unknown_earlier_codes_are_rejected_before_reading(self):
        for option in ("--select", "--ignore"):
            with self.subTest(option=option), patch("dotenv_lint.cli._read") as read:
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as error:
                    main([option, "E999", option, "W001"])
                self.assertEqual(error.exception.code, 2)
                self.assertIn("unknown rule codes: E999", errors.getvalue())
                read.assert_not_called()

    def test_empty_ignore_occurrence_does_not_reset_previous_codes(self):
        self.assertEqual(self.run_cli("--ignore", "E003,W001", "--ignore", ""), (0, ""))
