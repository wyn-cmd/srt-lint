import re

from .models import Finding

# Default thresholds follow common broadcast subtitle guidance
DEFAULTS = {
    "max_cps": 20.0,
    "max_chars": 42,
    "max_lines": 2,
    "min_duration": 0.8,
    "max_duration": 7.0,
}

# Tags such as <i> and {\an8} are not read aloud, so they do not count toward reading speed
TAG_RE = re.compile(r"<[^>]*>|\{\\[^}]*\}")


# Count the characters a viewer actually reads, ignoring markup and line breaks
def visible_chars(text):
    return len(TAG_RE.sub("", text).replace("\n", ""))


# Run every configured check over the parsed cues
def run_checks(cues, config=None):
    settings = dict(DEFAULTS)
    if config:
        settings.update(config)

    findings = []
    seen_index = {}
    previous = None

    for cue in cues:
        seconds = cue.duration_ms / 1000.0
        chars = visible_chars(cue.text)

        if cue.text.strip() == "":
            findings.append(
                Finding("empty", "cue has no text", cue.line_number, cue.index)
            )

        if cue.end_ms < cue.start_ms:
            findings.append(
                Finding(
                    "duration-short",
                    "cue ends before it starts",
                    cue.line_number,
                    cue.index,
                )
            )
        elif seconds < settings["min_duration"]:
            findings.append(
                Finding(
                    "duration-short",
                    f"cue lasts {seconds:.2f}s, under the {settings['min_duration']:.2f}s minimum",
                    cue.line_number,
                    cue.index,
                )
            )

        if seconds > settings["max_duration"]:
            findings.append(
                Finding(
                    "duration-long",
                    f"cue lasts {seconds:.2f}s, over the {settings['max_duration']:.2f}s maximum",
                    cue.line_number,
                    cue.index,
                )
            )

        # Reading speed is only meaningful when the cue has a positive duration
        if seconds > 0 and chars > 0:
            cps = chars / seconds
            if cps > settings["max_cps"]:
                findings.append(
                    Finding(
                        "cps",
                        f"{chars} characters in {seconds:.2f}s is {cps:.1f} cps, over the {settings['max_cps']:.1f} limit",
                        cue.line_number,
                        cue.index,
                    )
                )

        if len(cue.lines) > settings["max_lines"]:
            findings.append(
                Finding(
                    "lines",
                    f"cue has {len(cue.lines)} lines, over the {settings['max_lines']} line limit",
                    cue.line_number,
                    cue.index,
                )
            )

        longest = max((len(line) for line in cue.lines), default=0)
        if longest > settings["max_chars"]:
            findings.append(
                Finding(
                    "line-length",
                    f"a line is {longest} characters, over the {settings['max_chars']} character limit",
                    cue.line_number,
                    cue.index,
                )
            )

        if cue.index in seen_index:
            findings.append(
                Finding(
                    "duplicate-index",
                    f"index {cue.index} was already used by the cue on line {seen_index[cue.index]}",
                    cue.line_number,
                    cue.index,
                )
            )
        else:
            seen_index[cue.index] = cue.line_number

        if previous is not None:
            if cue.start_ms < previous.end_ms:
                findings.append(
                    Finding(
                        "overlap",
                        f"cue starts at {cue.start_ms / 1000:.3f}s while cue {previous.index} is still showing until {previous.end_ms / 1000:.3f}s",
                        cue.line_number,
                        cue.index,
                    )
                )
            if cue.start_ms < previous.start_ms:
                findings.append(
                    Finding(
                        "order",
                        f"cue starts before cue {previous.index} on line {previous.line_number}",
                        cue.line_number,
                        cue.index,
                    )
                )
        previous = cue

    findings.sort(key=lambda f: (f.line, f.code))
    return findings
