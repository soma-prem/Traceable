from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.github_service import (
    GitHubServiceError,
    GitHubValidationError,
    mask_token,
    validate_repository_access,
)
from services.settings_store import load_settings, save_settings

router = APIRouter()


class SettingsRequest(BaseModel):
    username: str
    repo: str
    branch: str
    token: str = ""


@router.get("/settings")
def get_settings() -> dict[str, object]:
    try:
        settings = load_settings()
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500, detail="Saved settings could not be read."
        ) from exc

    if settings is None:
        return {"configured": False}

    return {
        "configured": True,
        "username": settings["username"],
        "repo": settings["repo"],
        "branch": settings["branch"],
        "token_masked": mask_token(settings["token"]),
    }


@router.post("/settings")
def update_settings(request: SettingsRequest) -> dict[str, bool]:
    username = request.username.strip()
    repo = request.repo.strip()
    branch = request.branch.strip()
    if not username or not repo or not branch:
        raise HTTPException(
            status_code=400, detail="Username, repository, and branch are required."
        )

    try:
        existing_settings = load_settings()
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500, detail="Saved settings could not be read."
        ) from exc

    token = request.token.strip()
    if not token and existing_settings is not None:
        token = existing_settings["token"]
    if not token:
        raise HTTPException(status_code=400, detail="GitHub token is required.")

    try:
        validate_repository_access(username, repo, branch, token)
    except GitHubValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GitHubServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    try:
        save_settings(
            {
                "username": username,
                "repo": repo,
                "branch": branch,
                "token": token,
            }
        )
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail="Settings could not be saved."
        ) from exc

    return {"configured": True}
