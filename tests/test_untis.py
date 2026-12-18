from datetime import date
import unittest

import untis


class WeekRangeTests(unittest.TestCase):
    def test_week_range_defaults_to_current_week_on_weekday(self):
        monday, friday = untis.week_range(date(2026, 11, 18))  # Wednesday
        self.assertEqual(monday, date(2026, 11, 16))
        self.assertEqual(friday, date(2026, 11, 20))

    def test_week_range_defaults_to_next_week_on_weekend(self):
        monday, friday = untis.week_range(date(2026, 11, 22))  # Sunday
        self.assertEqual(monday, date(2026, 11, 23))
        self.assertEqual(friday, date(2026, 11, 27))

    def test_week_range_honors_explicit_offset(self):
        monday, friday = untis.week_range(date(2026, 11, 22), 0)
        self.assertEqual(monday, date(2026, 11, 16))
        self.assertEqual(friday, date(2026, 11, 20))


if __name__ == "__main__":
    unittest.main()
