# srt-lint

A small command line checker for SRT subtitle files. It reads a file, reports every cue that breaks common subtitle timing and readability rules, and exits non-zero so it can sit in a hook or a batch script.

No dependencies beyond the Python standard library.

## Why

Subtitle files drift: a cue overlaps the one before it, a line runs past the safe width, a translator packs a full sentence into half a second. Players will happily render all of it, so nothing complains until a viewer does. srt-lint complains first, with the line number of the offending block.

## Install

```
pip install .
```

Or run it straight from a checkout without installing anything:

```
python3 -m srt_lint examples/sample.srt
```

## Usage

```
srt-lint <file.srt> [--cps N] [--max-chars N] [--max-lines N] [--min-duration S] [--max-duration S] [--json] [--quiet]
```

Running it on the bundled example prints this and exits with code 1:

```
examples/sample.srt:5: overlap: cue starts at 4.600s while cue 1 is still showing until 5.000s
examples/sample.srt:9: duration-short: cue lasts 0.50s, under the 0.80s minimum
examples/sample.srt:13: cps: 63 characters in 3.00s is 21.0 cps, over the 20.0 limit
examples/sample.srt:13: line-length: a line is 63 characters, over the 42 character limit
examples/sample.srt:17: duration-long: cue lasts 8.00s, over the 7.00s maximum
examples/sample.srt:17: line-length: a line is 48 characters, over the 42 character limit
6 findings across 5 cues
```

With `--json` the same result comes back as a JSON object with the path, the cue count and one entry per finding, so a script can consume it without scraping text. `--quiet` suppresses output entirely and leaves only the exit code.

Exit codes: `0` clean, `1` findings, `2` the file could not be read.

## Checks

| Code | What it means | Default |
| --- | --- | --- |
| `parse` | The block index or timing line is malformed | always on |
| `empty` | The cue has no visible text | always on |
| `duration-short` | The cue is shorter than the minimum, or ends before it starts | 0.80s |
| `duration-long` | The cue stays on screen longer than the maximum | 7.00s |
| `cps` | Characters per second exceed the reading speed limit | 20 cps |
| `lines` | More lines in one cue than allowed | 2 |
| `line-length` | One line is wider than the safe character count | 42 |
| `overlap` | The cue starts while the previous cue is still showing | always on |
| `order` | The cue starts before the previous cue started | always on |
| `duplicate-index` | Two cues share the same index number | always on |

The defaults sit in the range commonly quoted for broadcast subtitles (20 characters per second, 42 characters per line, two lines, seven seconds on screen, a floor of about 0.8 seconds). They are starting points, not law: every threshold is a flag, and `run_checks` takes the same values as a dict.

Characters per second counts only what a viewer reads. HTML-ish tags such as `<i>` and ASS-style override blocks such as `{\an8}` are stripped before counting, and line breaks are not counted.

## Library use

```python
from srt_lint import parse_srt, run_checks

cues, parse_findings = parse_srt(open("movie.srt", encoding="utf-8-sig").read())
findings = parse_findings + run_checks(cues, {"max_cps": 17})
for finding in findings:
    print(finding.line, finding.code, finding.message)
```

`parse_srt` returns `(cues, findings)`; each cue exposes `index`, `start_ms`, `end_ms`, `duration_ms`, `lines`, `text` and `line_number`.

## What it tolerates

Byte order marks, CRLF line endings, a comma or a dot before the milliseconds, timing lines with no index number (the cue is numbered by position), and stray blank lines between blocks. A malformed timing line is reported and the broken block is skipped, so one bad cue does not hide the rest of the file.

## What it does not do

It does not parse WebVTT or ASS/SSA, and it does not rewrite the file. It only reads and reports. If a cue needs moving, that edit stays manual.

## Tests

```
python3 -m unittest discover -s tests
```

22 tests cover the parser (CRLF, BOM, missing indexes, malformed timing, dot separators), each check on its own, and the command line end to end, including that the JSON output agrees with the library and that the exit codes are right.

## License

MIT, see LICENSE.
