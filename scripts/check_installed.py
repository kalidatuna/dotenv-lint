"""Exercise the installed package without importing from the source checkout."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from importlib.metadata import distribution
from pathlib import Path


class InstalledPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.command = shutil.which("dotenv-lint")
        if cls.command is None:
            raise RuntimeError("Install dotenv-lint and put its console command on PATH first")
        cls.checkout = Path(__file__).resolve().parents[1]
        cls.directory = tempfile.TemporaryDirectory(prefix="dotenv-lint-installed-")
        cls.addClassCleanup(cls.directory.cleanup)
        cls.environment = os.environ.copy()
        cls.environment.pop("PYTHONPATH", None)

    def run_cli(self, *arguments, data=None, module=False):
        command = ([sys.executable, "-I", "-m", "dotenv_lint"] if module else [self.command])
        return subprocess.run(command + list(arguments), input=data, capture_output=True,
                              cwd=self.directory.name, env=self.environment)

    def test_both_entry_points_report_the_same_version(self):
        console = self.run_cli("--version")
        module = self.run_cli("--version", module=True)
        for result in (console, module):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            self.assertTrue(result.stdout.startswith(b"dotenv-lint "))
        self.assertEqual(console.stdout, module.stdout)

    def test_distribution_preserves_mit_license_metadata_and_text(self):
        package = distribution("dotenv-lint")
        self.assertEqual(package.metadata["License-Expression"], "MIT")
        self.assertEqual(package.metadata.get_all("License-File"), ["LICENSE"])
        self.assertEqual(
            package.read_text("licenses/LICENSE"),
            (self.checkout / "LICENSE").read_text(encoding="utf-8"),
        )

    def test_console_lints_fixture_against_example(self):
        fixtures = self.checkout / "tests" / "fixtures"
        result = self.run_cli(str(fixtures / "good.env"), "--example", str(fixtures / "example.env"))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))

    def test_isolated_module_preserves_json_and_jsonl_diagnostic_fields(self):
        for format_name in ("json", "jsonl"):
            with self.subTest(format_name=format_name):
                result = self.run_cli("-", "--format", format_name, "--stdin-filename", "配置.env",
                                      data=b"A=1\nA=2\n", module=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stderr, b"")
                records = json.loads(result.stdout) if format_name == "json" else [json.loads(result.stdout)]
                self.assertEqual([(r["file"], r["code"], r["line"], r["key"]) for r in records],
                                 [("配置.env", "E003", 2, "A")])

    def test_console_can_import_and_emit_github_annotations(self):
        result = self.run_cli("-", "--format", "github", "--stdin-filename", ".env",
                              data=b"A=1\nA=2\n")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.splitlines(),
                         [b"::error file=.env,line=2,title=E003::duplicate key 'A' (first defined on line 1)"])

    def test_isolated_module_handles_invalid_utf8(self):
        result = self.run_cli("-", "--format", "json", data=b"A=\xff\n", module=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"input is not valid UTF-8", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
