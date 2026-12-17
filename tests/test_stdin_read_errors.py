import contextlib
import errno
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from dotenv_lint.cli import main


class StdinReadErrorTests(unittest.TestCase):
    def assert_read_error(self, stream, arguments, message):
        output, errors = io.StringIO(), io.StringIO()
        with patch("sys.stdin", stream), contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(errors):
            self.assertEqual(main(arguments), 2)
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(errors.getvalue(), f"dotenv-lint: -: {message}\n")

    def test_unavailable_stdin_is_an_input_error_for_both_roles(self):
        for arguments in (["-"], ["unread.env", "--example", "-"]):
            with self.subTest(arguments=arguments):
                self.assert_read_error(None, arguments, "standard input is unavailable")

    def test_closed_stream_is_an_input_error(self):
        stream = io.StringIO()
        stream.close()
        self.assert_read_error(stream, ["-"], "standard input is unavailable")

    def test_stdin_io_failure_identifies_the_source_without_a_partial_report(self):
        stream = Mock(spec=io.TextIOWrapper)
        stream.closed = False
        stream.buffer.read.side_effect = OSError(errno.EIO, "read failed")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.env"
            source.write_text("A=1\nA=2\n", encoding="utf-8")
            self.assert_read_error(stream, [str(source), "-", "--format", "json"], "read failed")
