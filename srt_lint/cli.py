import argparse
import json
import sys

from .checks import DEFAULTS, run_checks
from .parser import parse_srt


# Build the command line interface for the srt-lint command
def build_parser():
    parser = argparse.ArgumentParser(
        prog="srt-lint",
        description="Check an SRT subtitle file for timing and readability problems.",
    )
    parser.add_argument("path", help="path to the .srt file to check")
    parser.add_argument(
        "--cps",
        type=float,
        default=DEFAULTS["max_cps"],
        dest="max_cps",
        help="maximum characters per second (default: %(default)s)",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULTS["max_chars"],
        dest="max_chars",
        help="maximum characters on one line (default: %(default)s)",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULTS["max_lines"],
        dest="max_lines",
        help="maximum lines in one cue (default: %(default)s)",
    )
    parser.add_argument(
        "--min-duration",
        type=float,
        default=DEFAULTS["min_duration"],
        dest="min_duration",
        help="minimum cue duration in seconds (default: %(default)s)",
    )
    parser.add_argument(
        "--max-duration",
        type=float,
        default=DEFAULTS["max_duration"],
        dest="max_duration",
        help="maximum cue duration in seconds (default: %(default)s)",
    )
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument(
        "--quiet", action="store_true", help="print nothing, only set the exit code"
    )
    return parser


# Read a file, lint it and return the process exit code
def main(argv=None):
    args = build_parser().parse_args(argv)

    try:
        with open(args.path, "r", encoding="utf-8-sig", errors="replace") as handle:
            data = handle.read()
    except OSError as exc:
        print(f"srt-lint: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2

    cues, findings = parse_srt(data)
    config = {
        "max_cps": args.max_cps,
        "max_chars": args.max_chars,
        "max_lines": args.max_lines,
        "min_duration": args.min_duration,
        "max_duration": args.max_duration,
    }
    findings.extend(run_checks(cues, config))
    findings.sort(key=lambda finding: (finding.line, finding.code))

    if args.json:
        print(
            json.dumps(
                {
                    "path": args.path,
                    "cues": len(cues),
                    "findings": [finding.as_dict() for finding in findings],
                },
                indent=2,
            )
        )
    elif not args.quiet:
        for finding in findings:
            print(f"{args.path}:{finding.line}: {finding.code}: {finding.message}")

    if not args.quiet and not args.json:
        plural = "finding" if len(findings) == 1 else "findings"
        print(f"{len(findings)} {plural} across {len(cues)} cues")

    return 1 if findings else 0
