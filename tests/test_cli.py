import json
import os
import subprocess
import sys
import tempfile
import unittest

from srt_lint.checks import run_checks
from srt_lint.parser import parse_srt

# The repository root, used as the working directory for module runs
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CLEAN = "\n".join(
    [
        "1",
        "00:00:01,000 --> 00:00:03,000",
        "A clean cue",
        "",
        "2",
        "00:00:03,500 --> 00:00:05,000",
        "Another clean cue",
        "",
    ]
)

DIRTY = "\n".join(
    [
        "1",
        "00:00:01,000 --> 00:00:01,500",
        "This line is far too long to be read comfortably in half a second",
        "",
        "2",
        "00:00:01,200 --> 00:00:02,000",
        "Overlapping",
        "",
    ]
)


# Run the real command line entry point the way a user would
def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "srt_lint", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


# End to end behaviour: exit codes, output shape and agreement with the library
class CliTests(unittest.TestCase):
    def write(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".srt", delete=False, encoding="utf-8"
        )
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_clean_file_exits_zero(self):
        result = run_cli(self.write(CLEAN))
        self.assertEqual(result.returncode, 0)
        self.assertIn("0 findings across 2 cues", result.stdout)

    def test_dirty_file_exits_one_and_names_the_problem(self):
        result = run_cli(self.write(DIRTY))
        self.assertEqual(result.returncode, 1)
        self.assertIn("cps", result.stdout)
        self.assertIn("overlap", result.stdout)
        self.assertIn("4 findings across 2 cues", result.stdout)

    def test_json_matches_library(self):
        path = self.write(DIRTY)
        result = run_cli(path, "--json")
        payload = json.loads(result.stdout)
        cues, findings = parse_srt(DIRTY)
        expected = findings + run_checks(cues)
        self.assertEqual(payload["cues"], len(cues))
        self.assertEqual(len(payload["findings"]), len(expected))
        self.assertEqual(
            [item["code"] for item in payload["findings"]],
            [finding.code for finding in expected],
        )

    def test_thresholds_can_be_loosened(self):
        path = self.write(CLEAN)
        result = run_cli(path, "--cps", "1", "--max-chars", "5")
        self.assertEqual(result.returncode, 1)
        self.assertIn("cps", result.stdout)

    def test_missing_file_exits_two(self):
        result = run_cli("/tmp/definitely-not-here.srt")
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot read", result.stderr)


if __name__ == "__main__":
    unittest.main()
