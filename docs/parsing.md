# Parsing behavior

`parse(text)` returns entries and syntax errors without reading files, evaluating
shell commands, expanding variables, or changing the process environment.

- One optional leading UTF-8 BOM is ignored. Any additional BOM is read as
  content, so a second leading BOM before a key triggers an invalid-name error
  (E002). A BOM inside a value is preserved.
- LF, CRLF, and CR separate physical lines, including mixed endings. File input,
  piped input, and direct parser calls use the same line numbers and syntax rules.
  Unicode separators inside quoted values remain content. Actual multiline
  quoted values are unsupported. The double-quoted `\r` escape remains value
  content, rather than starting a new physical line.
- `export` followed by a space or tab is accepted. `export=value` is an ordinary
  key named `export`.
- `A= # comment` has an empty value. `COLOR=#fff` preserves the hash value.
- Single quotes preserve literal text. Double quotes decode the documented
  escapes; unknown escapes keep their backslash.
- Text after a closing quote must be whitespace or a comment.

Assignments containing actual NUL bytes are syntax errors (E001). A literal
backslash followed by `0` remains text; it is not a supported escape.

The CLI reads files and piped input as UTF-8 with an optional BOM, independently
of the Python stream's locale encoding. Invalid encoding returns 2 and identifies
the failing input or example path on stderr (`'-'` for stdin). Paths are quoted
with non-ASCII and control characters escaped, without copying input contents.
Input read failures do not emit a partial lint report. Invalid filesystem paths
also return 2 without a traceback. If a command requests stdin and the stream
is unavailable or cannot be read, the CLI identifies `-` on stderr and returns
2, for both lint input and comparison templates.
Comparison templates must have valid syntax, valid key names, and unique keys.
Empty placeholder values in templates are allowed. Diagnostics include key names
and line numbers, without copying values.
Input-error diagnostics escape characters that stderr's encoding cannot represent,
preserving the filename and error details even with a strict ASCII stream.
Non-printable characters in key names are quoted and escaped in diagnostic
messages so invalid names cannot insert terminal controls into those messages.
The `key` field in Python issues and decoded JSON diagnostics retains the
original name; ordinary valid names keep their existing message text.
