"""Command-line interface for dotenv-lint."""

from __future__ import annotations

import argparse
import errno
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from . import __version__
from .github import annotation
from .parser import parse
from .rules import ERROR, RULE_CODES, RULE_DESCRIPTIONS, check, compare


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="dotenv-lint", description="Lint .env files.")
    ap.add_argument("files", nargs="*", default=[".env"], help="files to lint (default: .env)")
    ap.add_argument("-e", "--example", help="compare keys against this example file")
    ap.add_argument("--stdin-filename", metavar="NAME", help="use this diagnostic filename for input read from -")
    ap.add_argument("-f", "--format", choices=["text", "json", "jsonl", "github"], default="text")
    ap.add_argument("-q", "--quiet", action="store_true", help="suppress text diagnostics; keep exit status")
    ap.add_argument("--select", action="append", metavar="CODES",
                    help="only report these comma-separated rule codes; repeat to add codes")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="CODES",
        help="comma-separated rule codes to skip, e.g. W001,W003; repeat to add codes",
    )
    ap.add_argument("--list-rules", action="store_true", help="list supported rules without reading inputs")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    """Run the CLI and report unrepresentable diagnostic output without a traceback."""
    try:
        return _main(argv)
    except UnicodeEncodeError:
        _print_error("dotenv-lint: output encoding cannot represent diagnostics; use --format json or --format jsonl")
        return 2


def _main(argv: Optional[List[str]] = None) -> int:
    ap = build_parser()
    args = ap.parse_intermixed_args(argv)
    if args.stdin_filename is not None:
        if not args.stdin_filename.strip():
            ap.error("--stdin-filename requires a nonempty name")
        if "-" not in args.files:
            ap.error("--stdin-filename requires - as an input file")
    ignored = {c.strip().upper() for value in args.ignore for c in value.split(",") if c.strip()}
    if args.quiet and args.format != "text":
        ap.error("--quiet cannot be combined with machine-readable output")
    selected = RULE_CODES if args.select is None else {
        c.strip().upper() for value in args.select for c in value.split(",") if c.strip()
    }
    if not selected:
        ap.error("--select requires at least one rule code")
    unknown = (ignored | selected) - RULE_CODES
    if unknown:
        ap.error("unknown rule codes: " + ", ".join(sorted(unknown)))
    if args.list_rules:
        if args.format == "github":
            ap.error("--list-rules requires text, json, or jsonl output")
        rules = [dict(code=code, severity="error" if code.startswith("E") else "warning",
                      description=RULE_DESCRIPTIONS[code]) for code in sorted(RULE_CODES)]
        if args.format == "json":
            print(json.dumps(rules, indent=2))
        elif args.format == "jsonl":
            for rule in rules:
                print(json.dumps(rule))
        else:
            for rule in rules:
                print(f"{rule['code']} {rule['severity']}: {rule['description']}")
        return 0
    if args.example == "":
        ap.error("--example requires a nonempty path or - for stdin")
    if args.example == "-" and "-" in args.files:
        ap.error("stdin cannot be both an input file and the example")
    input_name = args.example
    try:
        example = parse(_read(args.example)) if args.example else None
        if example is not None:
            invalid = [issue for issue in check(example) if issue.severity == ERROR]
            if invalid:
                for issue in invalid:
                    _print_error(f"{_display_name(args.example)}:{issue.line}: {issue.code} error: {issue.message}")
                return 2
        texts = []
        for input_name in dict.fromkeys(args.files):
            texts.append((input_name, _read(input_name)))
    except UnicodeError:
        _print_error(f"dotenv-lint: {ascii(input_name)}: input is not valid UTF-8")
        return 2
    except OSError as exc:
        name = input_name if exc.filename is None else exc.filename
        reason = exc.strerror or "unable to read input"
        _print_error(f"dotenv-lint: {_display_name(str(name))}: {reason}")
        return 2
    except ValueError:
        _print_error("dotenv-lint: invalid input path")
        return 2

    failed = False
    report = []
    for name, text in texts:
        display_name = args.stdin_filename if name == "-" and args.stdin_filename is not None else name
        result = parse(text)
        issues = check(result)
        if example is not None:
            issues = sorted(issues + compare(result, example), key=lambda i: (i.line, i.code))
        issues = [i for i in issues if i.code in selected and i.code not in ignored]
        if args.format == "json":
            report.extend(dict(asdict(i), file=display_name) for i in issues)
        elif args.format == "jsonl":
            for issue in issues:
                print(json.dumps(dict(asdict(issue), file=display_name)))
        elif args.format == "github":
            for issue in issues:
                print(annotation(display_name, issue))
        elif not args.quiet:
            for issue in issues:
                print(f"{_display_name(display_name)}:{issue.line}: {issue.code} {issue.severity}: {issue.message}")
        failed = failed or any(args.strict or i.severity == ERROR for i in issues)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    return 1 if failed else 0


def _print_error(message: str) -> None:
    """Keep input diagnostics readable even on restrictive stderr streams."""
    encoding = getattr(sys.stderr, "encoding", None)
    if encoding:
        message = message.encode(encoding, errors="backslashreplace").decode(encoding)
    print(message, file=sys.stderr)


def _display_name(name: str) -> str:
    """Keep non-printable filename characters from changing text diagnostics."""
    return name if name.isprintable() else repr(name)


def _read(name: str) -> str:
    # Keep BOM handling in parse() so each input skips at most one leading mark.
    if name == "-":
        stream = sys.stdin
        if stream is None or getattr(stream, "closed", False):
            raise OSError(errno.EBADF, "standard input is unavailable")
        # Decode the original bytes, independent of locale or PYTHONIOENCODING.
        # String-only streams remain supported by callers embedding the CLI.
        if hasattr(stream, "buffer"):
            return stream.buffer.read().decode("utf-8")
        return stream.read()
    return Path(name).read_text(encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
