# A finding is one problem found in a subtitle file, tied to the line it came from
class Finding:
    def __init__(self, code, message, line, cue_index=None):
        self.code = code
        self.message = message
        self.line = line
        self.cue_index = cue_index

    def as_dict(self):
        return {
            "code": self.code,
            "message": self.message,
            "line": self.line,
            "cue": self.cue_index,
        }

    def __str__(self):
        return f"{self.code}: {self.message} (line {self.line})"

    def __repr__(self):
        return f"Finding({self.code!r}, line={self.line}, cue={self.cue_index})"
