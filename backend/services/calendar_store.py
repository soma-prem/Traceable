"""Local persistence for Mark down Calendar daily coding and revision status."""

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CALENDAR_FILE = DATA_DIR / "calendar.json"
_DATE_KEY_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_date_key(date_key: str) -> str:
    """Validate a YYYY-MM-DD calendar date key."""
    if not _DATE_KEY_PATTERN.fullmatch(date_key):
        raise ValueError("Date key must be in YYYY-MM-DD format.")
    return date_key


def _normalize_day_entry(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return {
            "coding_done": False,
            "revision_done": False,
            "checked_problems": [],
        }
    checked = raw.get("checked_problems")
    if not isinstance(checked, list):
        checked = []
    return {
        "coding_done": bool(raw.get("coding_done", False)),
        "revision_done": bool(raw.get("revision_done", False)),
        "checked_problems": [str(item) for item in checked if isinstance(item, str)],
    }


def load_calendar() -> dict[str, dict[str, Any]]:
    """Load saved calendar days, returning an empty mapping if none exists."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not CALENDAR_FILE.exists():
        return {}

    with CALENDAR_FILE.open("r", encoding="utf-8") as calendar_file:
        payload: Any = json.load(calendar_file)

    if not isinstance(payload, dict):
        raise ValueError(f"{CALENDAR_FILE} does not contain valid calendar data.")

    raw_days = payload.get("days", {})
    if not isinstance(raw_days, dict):
        raise ValueError(f"{CALENDAR_FILE} does not contain valid days mapping.")

    return {
        key: _normalize_day_entry(value)
        for key, value in raw_days.items()
        if isinstance(key, str) and _DATE_KEY_PATTERN.fullmatch(key)
    }


def save_calendar(days: dict[str, dict[str, Any]]) -> None:
    """Atomically save calendar days to the local data file."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    normalized = {
        "days": {
            validate_date_key(key): _normalize_day_entry(value)
            for key, value in sorted(days.items())
        }
    }
    temp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=DATA_DIR,
            prefix=".calendar-",
            suffix=".tmp",
            delete=False,
        ) as temp_file:
            temp_path = temp_file.name
            json.dump(normalized, temp_file, indent=2)
            temp_file.write("\n")
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, CALENDAR_FILE)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


def update_calendar_day(
    date_key: str,
    coding_done: bool | None = None,
    revision_done: bool | None = None,
    checked_problems: list[str] | None = None,
) -> dict[str, Any]:
    """Update one calendar day's state and persist it."""
    validate_date_key(date_key)
    days = load_calendar()
    entry = _normalize_day_entry(days.get(date_key))

    if coding_done is not None:
        entry["coding_done"] = coding_done
        if not coding_done:
            entry["revision_done"] = False
    if revision_done is not None:
        entry["revision_done"] = revision_done if entry["coding_done"] else False
    if checked_problems is not None:
        entry["checked_problems"] = list(dict.fromkeys(checked_problems))

    days[date_key] = entry
    save_calendar(days)
    return entry
