from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from services.github_service import (
    GitHubFileExistsError,
    GitHubServiceError,
    GitHubUploadError,
    upload_java_file,
)
from services.settings_store import load_settings

router = APIRouter()


class UploadRequest(BaseModel):
    code: str
    filename: str
    commit_message: str
    overwrite: bool = False
    folder: str = ""


@router.post("/upload", response_model=None)
def upload_code(request: UploadRequest) -> dict[str, object] | JSONResponse:
    try:
        settings = load_settings()
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500, detail="Saved settings could not be read."
        ) from exc

    if settings is None or any(
        not settings[field] for field in ("username", "repo", "branch", "token")
    ):
        raise HTTPException(
            status_code=400,
            detail="GitHub is not configured. Configure a repository in /settings.",
        )

    if not request.code.strip():
        raise HTTPException(status_code=400, detail="Java code cannot be empty.")
    filename = request.filename.strip()
    if not filename:
        raise HTTPException(status_code=400, detail="Java filename cannot be empty.")
    commit_message = request.commit_message.strip()
    if not commit_message:
        raise HTTPException(status_code=400, detail="Commit message cannot be empty.")

    try:
        result = upload_java_file(
            username=settings["username"],
            repo=settings["repo"],
            branch=settings["branch"],
            token=settings["token"],
            code=request.code,
            filename=filename,
            commit_message=commit_message,
            overwrite=request.overwrite,
            folder=request.folder.strip(),
        )
    except GitHubFileExistsError as exc:
        return JSONResponse(
            status_code=409,
            content={"exists": True, "filename": exc.filename},
        )
    except GitHubUploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except GitHubServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"success": True, **result}
