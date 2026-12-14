import io
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from exam_calendar import build_calendar, fold

HEADER = "id,title,start,end,source_url,status\n"
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


class CalendarTests(unittest.TestCase):
    def build(self, rows):
        return build_calendar(io.StringIO(HEADER + rows), NOW)

    def test_time_zone_and_midnight(self):
        content, count, _ = self.build("x,Deadline,2027-01-07T00:15+08:00,,https://example.org/a,confirmed\n")
        self.assertIn("DTSTART:20270106T161500Z\r\n", content)
        self.assertEqual(count, 1)

    def test_all_day_default_end(self):
        content, _, _ = self.build("x,Exam,2027-03-31,,https://example.org/a,confirmed\n")
        self.assertIn("DTEND;VALUE=DATE:20270401", content)

    def test_tentative_cannot_create_event(self):
        content, count, skipped = self.build("x,Tentative,,,,tentative\n")
        self.assertNotIn("VEVENT", content)
        self.assertEqual((count, skipped), (0, 1))

    def test_required_offset(self):
        with self.assertRaisesRegex(ValueError, "explicit UTC offset"):
            self.build("x,Exam,2027-02-01T09:00,,https://example.org/a,confirmed\n")

    def test_reversed_end(self):
        with self.assertRaisesRegex(ValueError, "after start"):
            self.build("x,Exam,2027-02-01,2027-01-01,https://example.org/a,confirmed\n")

    def test_https_source_required(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            self.build("x,Exam,2027-02-01,,http://example.org/a,confirmed\n")

    def test_duplicate_including_tentative(self):
        with self.assertRaisesRegex(ValueError, "duplicate id"):
            self.build("x,Exam,,,,tentative\nx,Exam,2027-02-01,,https://example.org/a,confirmed\n")

    def test_unicode_folding(self):
        original = "SUMMARY:" + "节点提醒" * 25
        folded = fold(original)
        self.assertEqual(folded.replace("\r\n ", ""), original)
        self.assertTrue(all(len(p.encode("utf-8")) <= 75 for p in folded.split("\r\n")))

    def test_cli_does_not_write_when_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp, "bad.csv")
            target = Path(tmp, "out.ics")
            source.write_text(HEADER + "x,Exam,bad,,,confirmed\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "exam_calendar.py", str(source),
                                     "--output", str(target)], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
