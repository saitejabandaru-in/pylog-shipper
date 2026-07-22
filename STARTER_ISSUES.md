# Starter issues for the team

These are 3 small, scoped, real tasks. Each is a separate good-first-issue.

## 1. Add `--format json|text|auto` flag to the CLI (good first issue)
**Task:** Currently the CLI assumes JSON-or-text auto-detect. Add an explicit
`--format` flag so users can force the parser.
**Acceptance:**
- `pylog-shipper --format json ...` parses only JSON
- `pylog-shipper --format text ...` parses only plain text
- `pylog-shipper --format auto ...` (default) keeps current behavior
- Add a unit test for each mode.

## 2. Add `shipper.dropped()` accessor and log on enqueue overflow (good first issue)
**Task:** When the queue is full we silently bump `self._failed`. Add a
`dropped()` method that returns that count and emit a one-time log line per
1000 dropped records.
**Acceptance:**
- New `dropped()` property
- Test that overflowing enqueue increments `dropped`
- One log message per 1000 drops (not per drop)

## 3. Document the JSON record schema in README (good first issue)
**Task:** Add a "Record schema" section to the README explaining the JSON
fields (`ts`, `level`, `message`, plus passthrough `extra` keys).
**Acceptance:**
- New "Record schema" section
- One example JSON record with explanation of each field
