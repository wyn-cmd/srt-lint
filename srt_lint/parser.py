import re

from .models import Finding

# A well formed SRT timing line, accepting a comma or a dot before the milliseconds
TIMING_RE = re.compile(
    r"^(\d{1,2}):([0-5]\d):([0-5]\d)[,.](\d{3})\s*-->\s*(\d{1,2}):([0-5]\d):([0-5]\d)[,.](\d{3})\s*$"
)

# A loose match used only to tell whether a line is meant to be a timing line
LOOSE_TIMING_RE = re.compile(r"^\s*\d{1,2}:\d{2}:\d{2}[,.]\d{1,3}\s*-->")


# One subtitle cue: the index it was written with, its span in milliseconds and its text
class Cue:
    def __init__(self, index, start_ms, end_ms, lines, line_number):
        self.index = index
        self.start_ms = start_ms
        self.end_ms = end_ms
        self.lines = lines
        self.line_number = line_number

    @property
    def duration_ms(self):
        return self.end_ms - self.start_ms

    @property
    def text(self):
        return "\n".join(self.lines)

    def __repr__(self):
        return f"Cue({self.index}, {self.start_ms}, {self.end_ms}, {self.lines!r})"


# Convert the four time fields on a timing line into milliseconds
def to_ms(hours, minutes, seconds, millis):
    if int(millis) >= 1000:
        raise ValueError("milliseconds field must be under 1000")
    return ((int(hours) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int(millis)


# Cut a long line down so a finding message stays readable
def short(text, limit=60):
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..."


# Parse SRT text into a list of cues plus any structural problems found on the way
def parse_srt(data):
    if not isinstance(data, str):
        raise TypeError("subtitle data must be a string")
    # Normalise newlines and drop a byte order mark so the rest of the parser is simple
    text = data.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.split("\n")
    cues = []
    findings = []
    i = 0
    total = len(lines)

    while i < total:
        current = lines[i].strip()
        if current == "":
            i += 1
            continue

        block_line = i + 1
        index = None

        if LOOSE_TIMING_RE.match(current):
            # No index line: number the cue by its position instead of rejecting the block
            index = len(cues) + 1
            timing_line = lines[i]
            i += 1
        else:
            if current.isdigit():
                index = int(current)
            else:
                findings.append(
                    Finding(
                        "parse",
                        "expected a numeric cue index, found " + short(current),
                        block_line,
                        None,
                    )
                )
            i += 1
            if i >= total:
                findings.append(
                    Finding("parse", "cue has no timing line", block_line, index)
                )
                break
            timing_line = lines[i]
            i += 1

        timing = TIMING_RE.match(timing_line.strip())
        if timing is None:
            findings.append(
                Finding(
                    "parse",
                    "malformed timing line: " + short(timing_line.strip()),
                    i,
                    index,
                )
            )
            # Skip the rest of the broken block so one bad cue does not cascade
            while i < total and lines[i].strip() != "":
                i += 1
            continue

        start_ms = to_ms(timing.group(1), timing.group(2), timing.group(3), timing.group(4))
        end_ms = to_ms(timing.group(5), timing.group(6), timing.group(7), timing.group(8))

        text_lines = []
        while i < total and lines[i].strip() != "":
            text_lines.append(lines[i].rstrip())
            i += 1

        cues.append(Cue(index, start_ms, end_ms, text_lines, block_line))

    return cues, findings
