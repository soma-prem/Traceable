from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.calendar_store import load_calendar, update_calendar_day

router = APIRouter()


class UpdateCalendarDayRequest(BaseModel):
    coding_done: bool | None = None
    revision_done: bool | None = None
    checked_problems: list[str] | None = None


@router.get("/calendar")
def get_calendar() -> dict[str, dict[str, dict[str, Any]]]:
    try:
        days = load_calendar()
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500, detail="Saved calendar data could not be read."
        ) from exc
    return {"days": days}


@router.put("/calendar/{date_key}")
def put_calendar_day(
    date_key: str, request: UpdateCalendarDayRequest
) -> dict[str, Any]:
    try:
        entry = update_calendar_day(
            date_key,
            coding_done=request.coding_done,
            revision_done=request.revision_done,
            checked_problems=request.checked_problems,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail="Calendar data could not be saved."
        ) from exc

    return {"date": date_key, "entry": entry}
