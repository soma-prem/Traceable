import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from routers import calendar as calendar_router
from routers.calendar import UpdateCalendarDayRequest
from services import calendar_store


class CalendarStoreTests(unittest.TestCase):
    def test_load_returns_empty_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            with patch.object(calendar_store, "DATA_DIR", tmp_path), patch.object(
                calendar_store, "CALENDAR_FILE", tmp_path / "calendar.json"
            ):
                self.assertEqual(calendar_store.load_calendar(), {})

    def test_update_and_persist_coding_revision_and_checked_problems(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            cal_file = tmp_path / "calendar.json"
            with patch.object(calendar_store, "DATA_DIR", tmp_path), patch.object(
                calendar_store, "CALENDAR_FILE", cal_file
            ):
                entry = calendar_store.update_calendar_day(
                    "2026-12-04", coding_done=True
                )
                self.assertEqual(
                    entry,
                    {
                        "coding_done": True,
                        "revision_done": False,
                        "checked_problems": [],
                    },
                )

                entry = calendar_store.update_calendar_day(
                    "2026-12-04",
                    revision_done=True,
                    checked_problems=["Main.java", "Main.java", "Sum.java"],
                )
                self.assertEqual(
                    entry,
                    {
                        "coding_done": True,
                        "revision_done": True,
                        "checked_problems": ["Main.java", "Sum.java"],
                    },
                )

                loaded = calendar_store.load_calendar()
                self.assertEqual(loaded["2026-12-04"], entry)

    def test_invalid_date_key_raises_http_400(self):
        with self.assertRaises(HTTPException) as raised:
            calendar_router.put_calendar_day(
                "2026/12/04",
                UpdateCalendarDayRequest(coding_done=True),
            )
        self.assertEqual(raised.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
