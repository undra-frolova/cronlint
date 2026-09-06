import unittest
from datetime import datetime

from cronlint.fields import FieldError, expand_field
from cronlint.lint import find_overlaps, parse_crontab


class ExpandFieldTest(unittest.TestCase):
    def test_wildcard_covers_range(self):
        self.assertEqual(expand_field("*", "minute"), set(range(60)))

    def test_step_and_range(self):
        self.assertEqual(expand_field("5-20/5", "minute"), {5, 10, 15, 20})

    def test_named_month(self):
        self.assertEqual(expand_field("jan,Jul", "month"), {1, 7})

    def test_sunday_alias(self):
        self.assertEqual(expand_field("7", "day_of_week"), {0})

    def test_out_of_range(self):
        with self.assertRaises(FieldError):
            expand_field("61", "minute")


class ParseCrontabTest(unittest.TestCase):
    def test_reports_bad_field_with_line_number(self):
        entries, problems = parse_crontab("0 3 * * 8 /bin/true\n")
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("day_of_week", problems[0].message)

    def test_ignores_comments_and_assignments(self):
        text = "# note\nSHELL=/bin/sh\n0 1 * * * /bin/true\n"
        entries, problems = parse_crontab(text)
        self.assertEqual(len(entries), 1)
        self.assertEqual(problems, [])

    def test_macro_entry(self):
        entries, problems = parse_crontab("@daily /bin/backup\n")
        self.assertEqual(problems, [])
        self.assertEqual(entries[0].command, "/bin/backup")


class OverlapTest(unittest.TestCase):
    def test_counts_shared_minutes(self):
        text = "*/30 * * * * /bin/a\n0 * * * * /bin/b\n"
        entries, problems = parse_crontab(text)
        self.assertEqual(problems, [])
        overlaps = find_overlaps(entries, datetime(2024, 5, 1, 0, 0), 60)
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0].count, 1)

    def test_window_rejects_zero(self):
        entries, _ = parse_crontab("0 0 * * * /bin/a\n")
        with self.assertRaises(ValueError):
            find_overlaps(entries, datetime(2024, 5, 1, 0, 0), 0)
