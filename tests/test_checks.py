import unittest

from srt_lint.checks import run_checks, visible_chars
from srt_lint.parser import Cue


# Build a cue directly so a check test does not depend on the parser
def cue(index, start, end, *lines):
    return Cue(index, start, end, list(lines), index * 10)


# The rules themselves, each exercised on the smallest file that can break them
class CheckTests(unittest.TestCase):
    def test_clean_file_has_no_findings(self):
        cues = [cue(1, 0, 2000, "Short and readable")]
        self.assertEqual(run_checks(cues), [])

    def test_overlap_and_order(self):
        cues = [
            cue(1, 1000, 5000, "One"),
            cue(2, 4000, 6000, "Two"),
            cue(3, 3000, 7000, "Three"),
        ]
        codes = [f.code for f in run_checks(cues)]
        self.assertEqual(codes.count("overlap"), 2)
        self.assertEqual(codes.count("order"), 1)

    def test_reading_speed(self):
        # 60 characters in one second is far above the default 20 cps, split over two lines so only cps fires
        lines = ["x" * 30, "y" * 30]
        findings = run_checks([cue(1, 0, 1000, *lines)])
        self.assertEqual([f.code for f in findings], ["cps"])
        self.assertIn("60.0 cps", findings[0].message)

    def test_cps_limit_is_configurable(self):
        text = "x" * 30
        strict = run_checks([cue(1, 0, 2000, text)], {"max_cps": 10})
        loose = run_checks([cue(1, 0, 2000, text)], {"max_cps": 40})
        self.assertEqual([f.code for f in strict], ["cps"])
        self.assertEqual(loose, [])

    def test_tags_are_not_counted_as_reading_load(self):
        self.assertEqual(visible_chars("<i>hi</i>"), 2)
        self.assertEqual(visible_chars("{\\an8}hi"), 2)

    def test_durations(self):
        short = run_checks([cue(1, 0, 300, "Hi")])
        long = run_checks([cue(1, 0, 9000, "Hi")])
        negative = run_checks([cue(1, 5000, 4000, "Hi")])
        self.assertEqual([f.code for f in short], ["duration-short"])
        self.assertEqual([f.code for f in long], ["duration-long"])
        self.assertEqual([f.code for f in negative], ["duration-short"])
        self.assertIn("ends before it starts", negative[0].message)

    def test_line_count_and_line_length(self):
        findings = run_checks([cue(1, 0, 4000, "a", "b", "c")])
        self.assertEqual([f.code for f in findings], ["lines"])
        findings = run_checks([cue(1, 0, 5000, "y" * 50)])
        self.assertEqual([f.code for f in findings], ["line-length"])
        self.assertIn("50 characters", findings[0].message)

    def test_empty_text(self):
        findings = run_checks([cue(1, 0, 2000, "   ")])
        self.assertEqual([f.code for f in findings], ["empty"])

    def test_duplicate_index(self):
        findings = run_checks([cue(1, 0, 2000, "One"), cue(1, 3000, 5000, "Two")])
        self.assertEqual([f.code for f in findings], ["duplicate-index"])

    def test_findings_are_sorted_by_line(self):
        cues = [
            cue(2, 1000, 4000, "y" * 50),
            cue(1, 0, 4500, "z" * 50),
        ]
        lines = [f.line for f in run_checks(cues)]
        self.assertEqual(lines, sorted(lines))


if __name__ == "__main__":
    unittest.main()
