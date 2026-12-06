import unittest

from srt_lint.parser import parse_srt

SAMPLE = "\n".join(
    [
        "1",
        "00:00:01,000 --> 00:00:03,000",
        "First line",
        "",
        "2",
        "00:00:04,500 --> 00:00:06,000",
        "Second cue",
        "wrapped text",
        "",
    ]
)


# The parser itself: time conversion, block splitting and tolerance for messy files
class ParserTests(unittest.TestCase):
    def test_basic_parse(self):
        cues, findings = parse_srt(SAMPLE)
        self.assertEqual(findings, [])
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].index, 1)
        self.assertEqual(cues[0].start_ms, 1000)
        self.assertEqual(cues[0].end_ms, 3000)
        self.assertEqual(cues[0].duration_ms, 2000)
        self.assertEqual(cues[0].text, "First line")
        self.assertEqual(cues[1].lines, ["Second cue", "wrapped text"])

    def test_hour_field_and_dot_separator(self):
        data = "1\n01:02:03.250 --> 01:02:04.000\nhello\n"
        cues, findings = parse_srt(data)
        self.assertEqual(findings, [])
        self.assertEqual(cues[0].start_ms, 3723250)

    def test_crlf_and_bom(self):
        data = "\ufeff" + SAMPLE.replace("\n", "\r\n")
        cues, findings = parse_srt(data)
        self.assertEqual(findings, [])
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].lines, ["First line"])

    def test_missing_index_is_synthesised(self):
        data = "00:00:01,000 --> 00:00:02,000\nno index\n"
        cues, findings = parse_srt(data)
        self.assertEqual(findings, [])
        self.assertEqual(cues[0].index, 1)

    def test_malformed_timing_does_not_swallow_the_next_cue(self):
        data = "1\n00:00:99,000 --> 00:00:02,000\nbad\n\n2\n00:00:03,000 --> 00:00:04,000\ngood\n"
        cues, findings = parse_srt(data)
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0].text, "good")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].code, "parse")
        self.assertEqual(findings[0].line, 2)

    def test_non_numeric_index_is_reported(self):
        data = "one\n00:00:01,000 --> 00:00:02,000\nhello\n"
        cues, findings = parse_srt(data)
        self.assertEqual(len(cues), 1)
        self.assertEqual([f.code for f in findings], ["parse"])

    def test_empty_input(self):
        cues, findings = parse_srt("\n\n\n")
        self.assertEqual(cues, [])
        self.assertEqual(findings, [])

    def test_non_string_input_is_rejected(self):
        with self.assertRaises(TypeError):
            parse_srt(None)


if __name__ == "__main__":
    unittest.main()
