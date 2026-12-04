"""Local persistence for GitHub repository settings."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"
_SETTINGS_FIELDS = ("username", "repo", "branch", "token")


def load_settings() -> dict[str, str] | None:
    """Load saved settings, returning None when no settings file exists."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SETTINGS_FILE.exists():
        return None

    with SETTINGS_FILE.open("r", encoding="utf-8") as settings_file:
        settings: Any = json.load(settings_file)
    if not isinstance(settings, dict) or any(
        not isinstance(settings.get(field), str) for field in _SETTINGS_FIELDS
    ):
        raise ValueError(f"{SETTINGS_FILE} does not contain valid settings.")
    return {field: settings[field] for field in _SETTINGS_FIELDS}


def save_settings(settings: dict[str, str]) -> None:
    """Atomically save all supported settings fields to the local data file."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    normalized = {field: settings[field] for field in _SETTINGS_FIELDS}
    temp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=DATA_DIR,
            prefix=".settings-",
            suffix=".tmp",
            delete=False,
        ) as temp_file:
            temp_path = temp_file.name
            json.dump(normalized, temp_file, indent=2)
            temp_file.write("\n")
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, SETTINGS_FILE)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)
