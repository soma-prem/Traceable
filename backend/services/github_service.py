"""GitHub API checks used when configuring the local repository connection."""

import base64
from concurrent.futures import ThreadPoolExecutor
import re
from urllib.parse import quote

import requests


GITHUB_API_URL = "https://api.github.com"
REQUEST_TIMEOUT_SECONDS = 10
_TOKEN_PREFIXES = ("github_pat_", "ghp_", "gho_", "ghu_", "ghs_", "ghr_")
_JAVA_FILENAME_PATTERN = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*\.java")
_FOLDER_PATTERN = re.compile(r"[A-Za-z0-9_-]+")


class GitHubValidationError(ValueError):
    """The token cannot access the requested repository or branch."""


class GitHubServiceError(RuntimeError):
    """GitHub could not complete a request because its API was unavailable."""


class GitHubUploadError(RuntimeError):
    """GitHub rejected a file upload request."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


class GitHubFileExistsError(RuntimeError):
    """The target Java file already exists and overwrite was not confirmed."""

    def __init__(self, filename: str):
        super().__init__(f"File '{filename}' already exists.")
        self.filename = filename


class GitHubRepositoryError(RuntimeError):
    """GitHub rejected a repository file operation."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "Java-Practice-Lab",
    }


def _upload_error_message(status_code: int) -> str:
    messages = {
        401: "GitHub rejected the saved token. Update your token in /settings.",
        403: (
            "GitHub denied the upload. Ensure the token has Contents: Read and "
            "write permission for this repository."
        ),
        404: "GitHub could not find the repository, branch, or file.",
        422: (
            "GitHub rejected the upload. Check the commit message and repository "
            "contents, then try again."
        ),
    }
    return messages.get(
        status_code, f"GitHub rejected the upload (HTTP {status_code})."
    )


def _check_upload_response(response: requests.Response) -> None:
    if response.status_code in {401, 403, 404, 422}:
        raise GitHubUploadError(
            response.status_code, _upload_error_message(response.status_code)
        )
    if not response.ok:
        raise GitHubServiceError(
            f"GitHub upload request failed (HTTP {response.status_code})."
        )


def mask_token(token: str) -> str:
    """Mask a token while retaining a recognizable prefix and last four chars."""
    prefix = next((item for item in _TOKEN_PREFIXES if token.startswith(item)), "")
    suffix = token[-4:] if len(token) > 4 else ""
    return f"{prefix}****{suffix}"


def validate_repository_access(
    username: str, repo: str, branch: str, token: str
) -> None:
    """Verify repository visibility and branch existence with GitHub."""
    headers = _headers(token)
    repository_path = (
        f"{quote(username, safe='')}/{quote(repo, safe='')}"
    )
    repository_url = f"{GITHUB_API_URL}/repos/{repository_path}"

    try:
        repository_response = requests.get(
            repository_url,
            headers=headers,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to validate the repository. Please try again."
        ) from exc

    if repository_response.status_code == 401:
        raise GitHubValidationError("Invalid GitHub token.")
    if repository_response.status_code == 404:
        raise GitHubValidationError(
            "Repository not found or the token does not have access to it."
        )
    if repository_response.status_code == 403:
        raise GitHubValidationError(
            "GitHub denied access to the repository. Check the token's repository "
            "access and Contents permission."
        )
    if not repository_response.ok:
        raise GitHubServiceError(
            f"GitHub could not validate the repository (HTTP "
            f"{repository_response.status_code})."
        )

    branch_url = (
        f"{repository_url}/branches/{quote(branch, safe='')}"
    )
    try:
        branch_response = requests.get(
            branch_url,
            headers=headers,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to validate the branch. Please try again."
        ) from exc

    if branch_response.status_code == 401:
        raise GitHubValidationError("Invalid GitHub token.")
    if branch_response.status_code == 404:
        raise GitHubValidationError(
            f"Branch '{branch}' was not found in repository '{username}/{repo}'."
        )
    if branch_response.status_code == 403:
        raise GitHubValidationError(
            "GitHub denied access while checking the branch. Check the token's "
            "repository access and Contents permission."
        )
    if not branch_response.ok:
        raise GitHubServiceError(
            f"GitHub could not validate the branch (HTTP "
            f"{branch_response.status_code})."
        )


def upload_java_file(
    username: str,
    repo: str,
    branch: str,
    token: str,
    code: str,
    filename: str,
    commit_message: str,
    overwrite: bool = False,
    folder: str = "",
) -> dict[str, str]:
    """Create or update a Java source file in a GitHub repository."""
    if not _JAVA_FILENAME_PATTERN.fullmatch(filename):
        raise ValueError(
            "Filename must be a valid Java filename ending in .java."
        )
    clean_folder = folder.strip()
    if clean_folder and not _FOLDER_PATTERN.fullmatch(clean_folder):
        raise ValueError(
            "Folder name must contain only letters, numbers, hyphens, or underscores."
        )

    repo_path = f"{clean_folder}/{filename}" if clean_folder else filename
    content_url = (
        f"{GITHUB_API_URL}/repos/{quote(username, safe='')}/"
        f"{quote(repo, safe='')}/contents/{quote(repo_path, safe='/')}"
    )
    headers = _headers(token)

    try:
        existing_file = requests.get(
            content_url,
            headers=headers,
            params={"ref": branch},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to check the Java file. Please try again."
        ) from exc

    file_sha: str | None = None
    if existing_file.status_code == 200:
        if not overwrite:
            raise GitHubFileExistsError(repo_path)
        try:
            file_sha = existing_file.json()["sha"]
        except (ValueError, KeyError, TypeError) as exc:
            raise GitHubServiceError(
                "GitHub did not return a file SHA for the existing Java file."
            ) from exc
        if not isinstance(file_sha, str) or not file_sha:
            raise GitHubServiceError(
                "GitHub did not return a file SHA for the existing Java file."
            )
    elif existing_file.status_code != 404:
        _check_upload_response(existing_file)

    payload: dict[str, str] = {
        "message": commit_message,
        "content": base64.b64encode(code.encode("utf-8")).decode("ascii"),
        "branch": branch,
    }
    if file_sha is not None:
        payload["sha"] = file_sha

    try:
        upload_response = requests.put(
            content_url,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to upload the Java file. Please try again."
        ) from exc

    _check_upload_response(upload_response)
    try:
        result = upload_response.json()
        commit_url = result["commit"]["html_url"]
        file_url = result["content"]["html_url"]
    except (ValueError, KeyError, TypeError) as exc:
        raise GitHubServiceError(
            "GitHub accepted the upload but returned an incomplete response."
        ) from exc

    if not isinstance(commit_url, str) or not isinstance(file_url, str):
        raise GitHubServiceError(
            "GitHub accepted the upload but returned an incomplete response."
        )

    return {
        "filename": repo_path,
        "action": "updated" if file_sha is not None else "created",
        "commit_url": commit_url,
        "file_url": file_url,
    }


def _repository_url(username: str, repo: str) -> str:
    return (
        f"{GITHUB_API_URL}/repos/{quote(username, safe='')}/"
        f"{quote(repo, safe='')}"
    )


def _raise_repository_response_error(
    status_code: int, operation: str, filename: str | None = None
) -> None:
    if status_code == 401:
        message = "GitHub rejected the saved token. Update your token in /settings."
    elif status_code == 403:
        message = "GitHub denied access to repository contents. Check the token's permissions."
    elif status_code == 404:
        if filename is None:
            message = "The repository or configured branch could not be found."
        else:
            message = f"File '{filename}' was not found in the repository."
    elif status_code == 422 and operation == "delete":
        message = f"GitHub rejected the deletion of '{filename}'. Refresh the file list and try again."
    elif status_code == 422:
        message = "GitHub rejected the repository file request."
    else:
        raise GitHubServiceError(
            f"GitHub could not {operation} repository files (HTTP {status_code})."
        )

    raise GitHubRepositoryError(status_code, message)


def _validate_repository_path(filename: str) -> None:
    if (
        not filename
        or filename != filename.strip()
        or filename.startswith("/")
        or filename.endswith("/")
        or "\\" in filename
        or any(ord(character) < 32 or ord(character) == 127 for character in filename)
    ):
        raise ValueError("A valid repository file path is required.")
    segments = filename.split("/")
    if any(not segment or segment in {".", ".."} for segment in segments):
        raise ValueError("A valid repository file path is required.")


def _get_file_last_modified(
    username: str, repo: str, branch: str, token: str, filename: str
) -> str | None:
    """Return the ISO 8601 timestamp of the latest commit touching filename."""
    commits_url = f"{_repository_url(username, repo)}/commits"
    try:
        response = requests.get(
            commits_url,
            headers=_headers(token),
            params={"sha": branch, "path": filename, "per_page": 1},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        return None

    if not response.ok:
        return None

    try:
        commits = response.json()
    except ValueError:
        return None

    if not isinstance(commits, list) or not commits:
        return None

    first_commit = commits[0]
    if not isinstance(first_commit, dict):
        return None
    commit_info = first_commit.get("commit")
    if not isinstance(commit_info, dict):
        return None
    committer = commit_info.get("committer") or commit_info.get("author")
    if not isinstance(committer, dict):
        return None
    date_str = committer.get("date")
    return date_str if isinstance(date_str, str) and date_str else None


def _extract_files_from_contents(
    contents: list[object], prefix: str = ""
) -> list[dict[str, str | int | None]]:
    files: list[dict[str, str | int | None]] = []
    for item in contents:
        if not isinstance(item, dict) or item.get("type") != "file":
            continue
        name = item.get("name")
        html_url = item.get("html_url")
        size = item.get("size")
        if (
            not isinstance(name, str)
            or not isinstance(html_url, str)
            or not isinstance(size, int)
        ):
            raise GitHubServiceError(
                "GitHub returned incomplete information for a repository file."
            )
        if prefix and name == ".gitkeep":
            continue
        full_name = f"{prefix}/{name}" if prefix else name
        files.append({"name": full_name, "size": size, "html_url": html_url})
    return files


def list_repository_files(
    username: str, repo: str, branch: str, token: str
) -> list[dict[str, str | int | None]]:
    """List regular files at the repository root and in the Leetcode folder."""
    contents_url = f"{_repository_url(username, repo)}/contents"
    try:
        response = requests.get(
            contents_url,
            headers=_headers(token),
            params={"ref": branch},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to list repository files. Please try again."
        ) from exc

    if not response.ok:
        _raise_repository_response_error(response.status_code, "list")

    try:
        contents = response.json()
    except ValueError as exc:
        raise GitHubServiceError(
            "GitHub returned an invalid repository file list."
        ) from exc
    if not isinstance(contents, list):
        raise GitHubServiceError("GitHub returned an invalid repository file list.")

    files = _extract_files_from_contents(contents)

    has_leetcode_dir = any(
        isinstance(item, dict)
        and item.get("type") == "dir"
        and item.get("name") == "Leetcode"
        for item in contents
    )
    if has_leetcode_dir:
        try:
            lc_response = requests.get(
                f"{contents_url}/Leetcode",
                headers=_headers(token),
                params={"ref": branch},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise GitHubServiceError(
                "Could not reach GitHub to list Leetcode files. Please try again."
            ) from exc

        if lc_response.ok:
            try:
                lc_contents = lc_response.json()
            except ValueError as exc:
                raise GitHubServiceError(
                    "GitHub returned an invalid Leetcode file list."
                ) from exc
            if isinstance(lc_contents, list):
                files.extend(
                    _extract_files_from_contents(lc_contents, prefix="Leetcode")
                )
        elif lc_response.status_code != 404:
            _raise_repository_response_error(lc_response.status_code, "list")

    if files:
        max_workers = min(8, len(files))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            dates = list(
                executor.map(
                    lambda item: _get_file_last_modified(
                        username, repo, branch, token, str(item["name"])
                    ),
                    files,
                )
            )
        for item, last_modified in zip(files, dates):
            item["last_modified"] = last_modified

    return sorted(files, key=lambda item: str(item["name"]).casefold())


def delete_repository_file(
    username: str,
    repo: str,
    branch: str,
    token: str,
    filename: str,
    commit_message: str,
) -> dict[str, str]:
    """Delete one repository file and return the resulting commit URL."""
    _validate_repository_path(filename)
    contents_url = (
        f"{_repository_url(username, repo)}/contents/{quote(filename, safe='/')}"
    )
    headers = _headers(token)

    try:
        existing_file = requests.get(
            contents_url,
            headers=headers,
            params={"ref": branch},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to check the file before deleting it."
        ) from exc

    if not existing_file.ok:
        _raise_repository_response_error(
            existing_file.status_code, "delete", filename
        )

    try:
        sha = existing_file.json()["sha"]
    except (ValueError, KeyError, TypeError) as exc:
        raise GitHubServiceError(
            "GitHub did not return a file SHA for the file being deleted."
        ) from exc
    if not isinstance(sha, str) or not sha:
        raise GitHubServiceError(
            "GitHub did not return a file SHA for the file being deleted."
        )

    try:
        delete_response = requests.delete(
            contents_url,
            headers=headers,
            json={
                "message": commit_message,
                "sha": sha,
                "branch": branch,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to delete the repository file."
        ) from exc

    if not delete_response.ok:
        _raise_repository_response_error(
            delete_response.status_code, "delete", filename
        )

    try:
        commit_url = delete_response.json()["commit"]["html_url"]
    except (ValueError, KeyError, TypeError) as exc:
        raise GitHubServiceError(
            "GitHub accepted the deletion but returned an incomplete response."
        ) from exc
    if not isinstance(commit_url, str) or not commit_url:
        raise GitHubServiceError(
            "GitHub accepted the deletion but returned an incomplete response."
        )

    return {"filename": filename, "commit_url": commit_url}


def get_repository_file_content(
    username: str, repo: str, branch: str, token: str, filename: str
) -> dict[str, str]:
    """Fetch and decode the text content of a repository file."""
    _validate_repository_path(filename)
    contents_url = (
        f"{_repository_url(username, repo)}/contents/{quote(filename, safe='/')}"
    )

    try:
        response = requests.get(
            contents_url,
            headers=_headers(token),
            params={"ref": branch},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubServiceError(
            "Could not reach GitHub to fetch the file content. Please try again."
        ) from exc

    if not response.ok:
        _raise_repository_response_error(response.status_code, "read", filename)

    try:
        payload = response.json()
        encoded_content = payload["content"]
        html_url = payload.get("html_url", "")
    except (ValueError, KeyError, TypeError) as exc:
        raise GitHubServiceError(
            "GitHub returned an incomplete response for the file content."
        ) from exc

    if not isinstance(encoded_content, str):
        raise GitHubServiceError(
            "GitHub returned an invalid content payload for the file."
        )

    try:
        decoded_content = base64.b64decode(encoded_content).decode(
            "utf-8", errors="replace"
        )
    except (ValueError, TypeError) as exc:
        raise GitHubServiceError(
            "Could not decode the file content returned by GitHub."
        ) from exc

    return {
        "filename": filename,
        "content": decoded_content,
        "html_url": html_url if isinstance(html_url, str) else "",
    }
