from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.github_service import (
    GitHubRepositoryError,
    GitHubServiceError,
    delete_repository_file,
    get_repository_file_content,
    list_repository_files,
)
from services.settings_store import load_settings

router = APIRouter()


class DeleteFileRequest(BaseModel):
    filename: str
    commit_message: str


def _configured_settings() -> dict[str, str]:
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
    return settings


@router.get("/files")
def get_repository_files() -> dict[str, list[dict[str, str | int | None]]]:
    settings = _configured_settings()
    try:
        files = list_repository_files(
            settings["username"],
            settings["repo"],
            settings["branch"],
            settings["token"],
        )
    except GitHubRepositoryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except GitHubServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"files": files}


@router.get("/files/{filename:path}")
def get_file_content(filename: str) -> dict[str, str]:
    settings = _configured_settings()
    clean_name = filename.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Filename cannot be empty.")

    try:
        return get_repository_file_content(
            settings["username"],
            settings["repo"],
            settings["branch"],
            settings["token"],
            clean_name,
        )
    except GitHubRepositoryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except GitHubServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/files")
def delete_file(request: DeleteFileRequest) -> dict[str, str | bool]:
    settings = _configured_settings()
    filename = request.filename.strip()
    commit_message = request.commit_message.strip()
    if not filename:
        raise HTTPException(status_code=400, detail="Filename cannot be empty.")
    if not commit_message:
        raise HTTPException(status_code=400, detail="Commit message cannot be empty.")

    try:
        result = delete_repository_file(
            settings["username"],
            settings["repo"],
            settings["branch"],
            settings["token"],
            filename,
            commit_message,
        )
    except GitHubRepositoryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except GitHubServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, **result}
