import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

from fastapi import HTTPException

from routers import settings as settings_router
from routers.settings import SettingsRequest
from services import github_service, settings_store


class SettingsStoreTests(unittest.TestCase):
    def test_load_and_save_settings_creates_data_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir) / "data"
            settings_file = data_dir / "settings.json"
            expected = {
                "username": "octocat",
                "repo": "hello-world",
                "branch": "main",
                "token": "ghp_exampletoken1234",
            }
            with patch.object(settings_store, "DATA_DIR", data_dir), patch.object(
                settings_store, "SETTINGS_FILE", settings_file
            ):
                self.assertIsNone(settings_store.load_settings())
                settings_store.save_settings(expected)
                self.assertEqual(settings_store.load_settings(), expected)

            self.assertEqual(
                json.loads(settings_file.read_text(encoding="utf-8")), expected
            )


class SettingsRouteTests(unittest.TestCase):
    @patch("routers.settings.load_settings", return_value=None)
    def test_get_settings_reports_unconfigured(self, _load):
        self.assertEqual(settings_router.get_settings(), {"configured": False})

    @patch(
        "routers.settings.load_settings",
        return_value={
            "username": "octocat",
            "repo": "hello-world",
            "branch": "main",
            "token": "ghp_exampletoken1234",
        },
    )
    def test_get_settings_masks_token(self, _load):
        result = settings_router.get_settings()

        self.assertEqual(
            result,
            {
                "configured": True,
                "username": "octocat",
                "repo": "hello-world",
                "branch": "main",
                "token_masked": "ghp_****1234",
            },
        )
        self.assertNotIn("token", result)

    @patch("routers.settings.save_settings")
    @patch("routers.settings.validate_repository_access")
    @patch(
        "routers.settings.load_settings",
        return_value={
            "username": "old-user",
            "repo": "old-repo",
            "branch": "old-branch",
            "token": "ghp_keepthis1234",
        },
    )
    def test_empty_update_token_keeps_existing_token(
        self, _load, validate_mock, save_mock
    ):
        result = settings_router.update_settings(
            SettingsRequest(
                username="octocat",
                repo="hello-world",
                branch="main",
                token="",
            )
        )

        self.assertEqual(result, {"configured": True})
        validate_mock.assert_called_once_with(
            "octocat", "hello-world", "main", "ghp_keepthis1234"
        )
        save_mock.assert_called_once_with(
            {
                "username": "octocat",
                "repo": "hello-world",
                "branch": "main",
                "token": "ghp_keepthis1234",
            }
        )

    @patch("routers.settings.validate_repository_access")
    @patch("routers.settings.load_settings", return_value=None)
    def test_invalid_github_token_returns_http_400(
        self, _load, validate_mock
    ):
        validate_mock.side_effect = github_service.GitHubValidationError(
            "Invalid GitHub token."
        )

        with self.assertRaises(HTTPException) as raised:
            settings_router.update_settings(
                SettingsRequest(
                    username="octocat",
                    repo="hello-world",
                    branch="main",
                    token="ghp_bad",
                )
            )

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(raised.exception.detail, "Invalid GitHub token.")

    @patch("routers.settings.load_settings", return_value=None)
    def test_missing_token_returns_http_400(self, _load):
        with self.assertRaises(HTTPException) as raised:
            settings_router.update_settings(
                SettingsRequest(
                    username="octocat",
                    repo="hello-world",
                    branch="main",
                )
            )

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(raised.exception.detail, "GitHub token is required.")


class GitHubValidationTests(unittest.TestCase):
    @patch("services.github_service.requests.get")
    def test_checks_repository_and_encoded_branch_with_required_headers(
        self, get_mock
    ):
        get_mock.side_effect = [Mock(status_code=200, ok=True), Mock(status_code=200, ok=True)]

        github_service.validate_repository_access(
            "octocat", "hello-world", "feature/new", "ghp_secret"
        )

        self.assertEqual(
            get_mock.call_args_list,
            [
                call(
                    "https://api.github.com/repos/octocat/hello-world",
                    headers={
                        "Authorization": "Bearer ghp_secret",
                        "Accept": "application/vnd.github+json",
                        "User-Agent": "Java-Practice-Lab",
                    },
                    timeout=10,
                ),
                call(
                    "https://api.github.com/repos/octocat/hello-world/branches/feature%2Fnew",
                    headers={
                        "Authorization": "Bearer ghp_secret",
                        "Accept": "application/vnd.github+json",
                        "User-Agent": "Java-Practice-Lab",
                    },
                    timeout=10,
                ),
            ],
        )

    @patch("services.github_service.requests.get")
    def test_repository_404_returns_clear_validation_error(self, get_mock):
        get_mock.return_value = Mock(status_code=404, ok=False)

        with self.assertRaises(github_service.GitHubValidationError) as raised:
            github_service.validate_repository_access(
                "octocat", "missing", "main", "ghp_secret"
            )

        self.assertIn("Repository not found", str(raised.exception))

    @patch("services.github_service.requests.get")
    def test_branch_404_returns_clear_validation_error(self, get_mock):
        get_mock.side_effect = [
            Mock(status_code=200, ok=True),
            Mock(status_code=404, ok=False),
        ]

        with self.assertRaises(github_service.GitHubValidationError) as raised:
            github_service.validate_repository_access(
                "octocat", "hello-world", "missing", "ghp_secret"
            )

        self.assertIn("Branch 'missing' was not found", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
