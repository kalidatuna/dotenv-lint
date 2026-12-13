# Changelog

## Unreleased

### Added

- Combine codes from repeated `--select` and `--ignore` options instead of
  discarding earlier values. Validate every occurrence, with ignores taking
  precedence regardless of option order.
- Read lint input or the comparison template from stdin with `-`. Stdin cannot
  supply both sides of a comparison.
- Add `--stdin-filename NAME` to label piped lint input in diagnostics without
  opening a file. Physical input files keep their own names.
- Add `--quiet` for text exit-status checks without lint diagnostics.
- Add `--select CODES` to report only selected rules. `--ignore` removes rules
  from that selection; both filters also control the lint exit status.
- Add `--list-rules` to show the full rule inventory in text, JSON, or JSON Lines
  without reading input files.
- Add `--format jsonl` for one diagnostic per line and `--format github` for
  GitHub Actions annotations. Missing example keys produce file-level annotations.
- Document parsing behavior and automation workflows, including stdin labels,
  rule selection, diagnostic formats, and pipeline exit statuses.

### Fixed

- Escape non-printable characters in filenames and stdin labels in text
  diagnostics and input errors, preserving original structured filenames.
- Escape non-printable characters in key names in warning and comparison
  messages while preserving the original structured `key` field.
- Identify the failing input or template path in invalid UTF-8 errors, including
  stdin, with ASCII-safe path escaping and without printing input contents.
- Reject an explicitly empty `--example` path before reading lint input instead
  of silently disabling template comparison and potentially returning success.
- Accept tabbed `export` prefixes and BOM-prefixed direct parser input.
- Preserve Unicode separators in quoted values and parse comment-only values.
- Normalize LF, CRLF, and CR consistently for files, stdin, and direct parser
  calls, preserving diagnostic line numbers across input methods.
- Reject actual NUL bytes in assignments as E001 syntax errors.
- Decode piped input as UTF-8 regardless of the Python stream's locale encoding.
- Return exit status 2 without a traceback for invalid UTF-8 and invalid input
  paths.
- Reject malformed comparison templates before reading lint inputs, including
  stdin. Invalid syntax, invalid names, and duplicate keys remain input errors
  even when their rule codes are ignored or excluded; empty placeholders are allowed.
- Reject unknown rule codes in `--ignore` and `--select` instead of silently
  accepting typos. Codes are case-insensitive, and `--select` must not be empty.
- Deduplicate repeated input paths by exact spelling while keeping their first
  specified order.
- Return exit status 2 without a traceback when the output encoding cannot
  represent text or GitHub diagnostics. Earlier output may be incomplete. JSON
  and JSON Lines use ASCII-safe escapes that preserve Unicode when decoded.
- Add regression coverage for parser boundaries, literal values, value-free
  diagnostics, input/output failures, and executable module behavior.

## 0.1.0 - 2026-10-11

First release.

- Parser for `KEY=VALUE` lines with `export` prefix, inline comments,
  single quotes, and double quotes with `\n \t \r \" \\` escapes
- Rules E001-E004 and W001-W003 (see README)
- Comparison against an example file with `--example`
- `--strict`, `--ignore`, and `--format json` options
- UTF-8 BOM and CRLF line endings accepted
- pre-commit hook definition
