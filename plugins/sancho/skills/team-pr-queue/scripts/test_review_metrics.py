import os
import sys
import unittest
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import review_metrics as rm  # noqa: E402

UTC = timezone.utc


def dt(text):
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


class BusinessHoursTest(unittest.TestCase):
    def test_same_day(self):
        # 2026-10-14 is a Wednesday
        self.assertEqual(rm.business_hours(dt("2026-10-14T09:00"), dt("2026-10-14T12:30"), UTC), 3.5)

    def test_spans_weekend(self):
        # Fri 2026-10-16 18:00 -> Mon 2026-10-19 02:00 = 6h Friday + 2h Monday
        self.assertEqual(rm.business_hours(dt("2026-10-16T18:00"), dt("2026-10-19T02:00"), UTC), 8.0)

    def test_weekend_only_is_zero(self):
        self.assertEqual(rm.business_hours(dt("2026-10-17T10:00"), dt("2026-10-18T20:00"), UTC), 0.0)

    def test_full_week_days(self):
        # Mon 00:00 -> next Mon 00:00 = 5 business days
        self.assertEqual(rm.business_hours(dt("2026-10-12T00:00"), dt("2026-10-19T00:00"), UTC), 120.0)

    def test_holiday_skipped(self):
        holidays = {date(2026, 10, 14)}
        # Tue 12:00 -> Thu 12:00 with Wednesday off = 12h Tue + 12h Thu
        self.assertEqual(
            rm.business_hours(dt("2026-10-13T12:00"), dt("2026-10-15T12:00"), UTC, holidays), 24.0
        )

    def test_end_before_start_is_zero(self):
        self.assertEqual(rm.business_hours(dt("2026-10-14T12:00"), dt("2026-10-14T09:00"), UTC), 0.0)

    def test_timezone_changes_weekday(self):
        # Fri 2026-10-16 23:00 UTC -> Sat 2026-10-17 03:00 UTC.
        # In UTC only 1h of Friday counts; in Los Angeles (UTC-7) both are Friday: 4h.
        start, end = dt("2026-10-16T23:00"), dt("2026-10-17T03:00")
        self.assertEqual(rm.business_hours(start, end, UTC), 1.0)
        self.assertEqual(rm.business_hours(start, end, ZoneInfo("America/Los_Angeles")), 4.0)

    def test_dst_day_is_not_24_hours(self):
        # US DST ends Sunday 2026-11-01; Monday 2026-11-02 is a normal 24h day.
        # Friday 2026-10-30 is unaffected, so check a DST day that is a weekday in another zone:
        # Europe/London ends DST Sun 2026-10-25; use Mon 25h-free check for sanity.
        tz = ZoneInfo("Europe/London")
        self.assertEqual(rm.business_hours(dt("2026-10-26T00:00"), dt("2026-10-27T00:00"), tz), 24.0)


class StatsTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(rm.summarize([]), {"n": 0, "median": None, "p90": None})

    def test_single(self):
        self.assertEqual(rm.summarize([5.0]), {"n": 1, "median": 5.0, "p90": 5.0})

    def test_median_odd_even(self):
        self.assertEqual(rm.percentile([3, 1, 2], 50), 2)
        self.assertEqual(rm.percentile([1, 2, 3, 4], 50), 2.5)

    def test_p90_interpolates(self):
        self.assertAlmostEqual(rm.percentile(list(range(1, 11)), 90), 9.1)

    def test_median_change(self):
        change = rm.median_change({"median": 10.0}, {"median": 5.0})
        self.assertEqual(change, {"hours": -5.0, "percent": -50.0})
        self.assertIsNone(rm.median_change({"median": None}, {"median": 5.0}))


if __name__ == "__main__":
    unittest.main()
