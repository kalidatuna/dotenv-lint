# Using dotenv-lint from Python

Install the package in the Python environment running your script, or run from
a source checkout. The API accepts text and returns records that your application
can inspect, filter, or serialize.

This example checks input against a template and prints JSON diagnostics:

```python
import json
from dataclasses import asdict

from dotenv_lint.parser import parse
from dotenv_lint.rules import ERROR, check, compare

example = parse("HOST=\nPORT=\n")
template_errors = [issue for issue in check(example) if issue.severity == ERROR]
if template_errors:
    raise ValueError("example contains invalid syntax, names, or duplicate keys")

result = parse("HOST=localhost\nDEBUG=1\n")
issues = sorted(check(result) + compare(result, example),
                key=lambda issue: (issue.line, issue.code))
print(json.dumps([asdict(issue) for issue in issues], indent=2))

failed = any(issue.severity == ERROR for issue in issues)
```

The output contains E004 for missing `PORT` at line 0 and W003 for extra `DEBUG`
at line 2. `failed` is true because E004 is an error. For input without a
template, use `issues = check(parse(text))`.

## Parsing and linting

`parse(text)` returns a `ParseResult` with two lists:

| Attribute | Contents |
| --- | --- |
| `entries` | `Entry` records with `key`, parsed `value`, one-based `line`, and `quote` |
| `errors` | `ParseError` records with one-based `line` and `message` |

`quote` is a single-quote character, a double-quote character, or `None`.
Values have surrounding quotes and comments removed and supported double-quote
escapes decoded. Variable references and shell commands stay literal. See
[parsing behavior](parsing.md) for exact syntax and newline rules.

Syntax errors are collected while parsing continues with subsequent lines.
An entry can still have an invalid name or repeat an earlier key. Run
`check(result)` to obtain all single-file findings, including parse errors
converted to E001 issues.

Each `Issue` has `code`, `severity`, `line`, `message`, and `key`.
Severity is `"error"` or `"warning"`. Syntax issues have `key=None`.
Diagnostics contain names and locations. Parsed entry records also expose values,
so choose which fields to include in your application's output.

## Comparing and reporting

`compare(result, example)` returns E004 for missing keys and W003 for extra keys.
It compares key presence regardless of values. Missing-key issues use line 0;
extra-key issues use the last input definition's line. Single-file and comparison
results are each sorted by line and code. Sort their combined list as above for
the same ordering used by the CLI.

Validate the template with `check(example)` before comparing. Empty template
values are allowed, so only error-severity findings invalidate a template.
`compare` does not run this validation or include single-file issues itself.

To read a file, pass `Path(".env").read_text(encoding="utf-8")` to `parse`,
using `Path` from `pathlib`. The parser handles the optional leading BOM.
The calling application handles file-read and decoding exceptions.

These functions return records. Your application chooses rule filters, output,
and exit status. To treat warnings as failures, use `failed = bool(issues)`
after applying any filters. The CLI adds `file` to its JSON records; API issues
contain the five fields listed above. The rule inventory is available through
`RULE_CODES` and `RULE_DESCRIPTIONS` in `dotenv_lint.rules`.
