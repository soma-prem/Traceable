import unittest
from unittest.mock import ANY, Mock, call, patch

from fastapi import HTTPException

from routers import repository as repository_router
from routers.repository import DeleteFileRequest
from services import github_service


_SETTINGS = {
    "username": "octocat",
    "repo": "hello-world",
    "branch": "main",
    "token": "ghp_exampletoken1234",
}


def _github_response(status_code, body=None):
    response = Mock(status_code=status_code, ok=200 <= status_code < 300)
    if body is not None:
        response.json.return_value = body
    return response


class RepositoryRouteTests(unittest.TestCase):
    @patch("routers.repository.list_repository_files", return_value=[])
    @patch("routers.repository.load_settings", return_value=_SETTINGS)
    def test_list_returns_repository_files(self, _load, list_mock):
        result = repository_router.get_repository_files()

        self.assertEqual(result, {"files": []})
        list_mock.assert_called_once_with(
            "octocat", "hello-world", "main", "ghp_exampletoken1234"
        )

    @patch("routers.repository.delete_repository_file")
    @patch("routers.repository.load_settings", return_value=_SETTINGS)
    def test_delete_trims_filename_and_commit_message(self, _load, delete_mock):
        delete_mock.return_value = {
            "filename": "Main.java",
            "commit_url": "https://github.com/octocat/hello-world/commit/abc",
        }

        result = repository_router.delete_file(
            DeleteFileRequest(
                filename=" Main.java ",
                commit_message=" Delete file: Main.java ",
            )
        )

        self.assertEqual(result["success"], True)
        delete_mock.assert_called_once_with(
            "octocat",
            "hello-world",
            "main",
            "ghp_exampletoken1234",
            "Main.java",
            "Delete file: Main.java",
        )

    @patch("routers.repository.load_settings", return_value=_SETTINGS)
    def test_delete_rejects_empty_commit_message(self, _load):
        with self.assertRaises(HTTPException) as raised:
            repository_router.delete_file(
                DeleteFileRequest(filename="Main.java", commit_message=" ")
            )

        self.assertEqual(raised.exception.status_code, 400)
        self.assertIn("Commit message", raised.exception.detail)


class GitHubRepositoryTests(unittest.TestCase):
    @patch("services.github_service.requests.get")
    def test_list_returns_sorted_root_files_and_ignores_directories(self, get_mock):
        def fake_get(url, headers=None, params=None, timeout=None):
            if url.endswith("/contents"):
                return _github_response(
                    200,
                    [
                        {
                            "type": "file",
                            "name": "z.java",
                            "size": 20,
                            "html_url": "https://github.com/o/r/blob/main/z.java",
                        },
                        {"type": "dir", "name": "src"},
                        {
                            "type": "file",
                            "name": "README.md",
                            "size": 10,
                            "html_url": "https://github.com/o/r/blob/main/README.md",
                        },
                    ],
                )
            if url.endswith("/commits") and params.get("path") == "z.java":
                return _github_response(
                    200,
                    [{"commit": {"committer": {"date": "2026-12-03T10:00:00Z"}}}],
                )
            return _github_response(500)

        get_mock.side_effect = fake_get

        result = github_service.list_repository_files(
            "octocat", "hello-world", "main", "ghp_token"
        )

        self.assertEqual([item["name"] for item in result], ["README.md", "z.java"])
        self.assertIsNone(result[0]["last_modified"])
        self.assertEqual(result[1]["last_modified"], "2026-12-03T10:00:00Z")
        get_mock.assert_any_call(
            "https://api.github.com/repos/octocat/hello-world/contents",
            headers=ANY,
            params={"ref": "main"},
            timeout=10,
        )

    @patch("services.github_service.requests.delete")
    @patch("services.github_service.requests.get")
    def test_delete_uses_current_sha_and_commit_message(self, get_mock, delete_mock):
        get_mock.return_value = _github_response(200, {"sha": "file-sha"})
        delete_mock.return_value = _github_response(
            200,
            {"commit": {"html_url": "https://github.com/o/r/commit/abc"}},
        )

        result = github_service.delete_repository_file(
            "octocat",
            "hello-world",
            "main",
            "ghp_token",
            "Main.java",
            "Delete file: Main.java",
        )

        self.assertEqual(
            result,
            {
                "filename": "Main.java",
                "commit_url": "https://github.com/o/r/commit/abc",
            },
        )
        self.assertEqual(
            get_mock.call_args,
            call(
                "https://api.github.com/repos/octocat/hello-world/contents/Main.java",
                headers=ANY,
                params={"ref": "main"},
                timeout=10,
            ),
        )
        self.assertEqual(
            delete_mock.call_args.kwargs["json"],
            {
                "message": "Delete file: Main.java",
                "sha": "file-sha",
                "branch": "main",
            },
        )

    @patch("services.github_service.requests.delete")
    @patch("services.github_service.requests.get")
    def test_missing_file_does_not_send_delete(self, get_mock, delete_mock):
        get_mock.return_value = _github_response(404)

        with self.assertRaises(github_service.GitHubRepositoryError) as raised:
            github_service.delete_repository_file(
                "octocat",
                "hello-world",
                "main",
                "ghp_token",
                "missing.txt",
                "Delete file: missing.txt",
            )

        self.assertEqual(raised.exception.status_code, 404)
        self.assertIn("was not found", str(raised.exception))
        delete_mock.assert_not_called()

    @patch("services.github_service.requests.delete")
    @patch("services.github_service.requests.get")
    def test_delete_rejects_paths(self, get_mock, delete_mock):
        with self.assertRaises(ValueError):
            github_service.delete_repository_file(
                "octocat",
                "hello-world",
                "main",
                "ghp_token",
                "../README.md",
                "Delete file: README.md",
            )

        get_mock.assert_not_called()
        delete_mock.assert_not_called()

    @patch("services.github_service.requests.get")
    def test_get_file_content_decodes_base64(self, get_mock):
        get_mock.return_value = _github_response(
            200,
            {
                "content": "cHVibGljIGNsYXNzIE1haW4ge30=\n",
                "html_url": "https://github.com/o/r/blob/main/Main.java",
            },
        )

        result = github_service.get_repository_file_content(
            "octocat", "hello-world", "main", "ghp_token", "Main.java"
        )

        self.assertEqual(
            result,
            {
                "filename": "Main.java",
                "content": "public class Main {}",
                "html_url": "https://github.com/o/r/blob/main/Main.java",
            },
        )

    @patch("services.github_service.requests.get")
    def test_list_includes_leetcode_folder_files_and_skips_gitkeep(self, get_mock):
        def fake_get(url, headers=None, params=None, timeout=None):
            if url.endswith("/contents"):
                return _github_response(
                    200,
                    [
                        {
                            "type": "file",
                            "name": "Main.java",
                            "size": 15,
                            "html_url": "https://github.com/o/r/blob/main/Main.java",
                        },
                        {"type": "dir", "name": "Leetcode"},
                        {"type": "dir", "name": "src"},
                    ],
                )
            if url.endswith("/contents/Leetcode"):
                return _github_response(
                    200,
                    [
                        {
                            "type": "file",
                            "name": ".gitkeep",
                            "size": 0,
                            "html_url": "https://github.com/o/r/blob/main/Leetcode/.gitkeep",
                        },
                        {
                            "type": "file",
                            "name": "TwoSum.java",
                            "size": 42,
                            "html_url": "https://github.com/o/r/blob/main/Leetcode/TwoSum.java",
                        },
                    ],
                )
            if url.endswith("/commits") and params.get("path") == "Leetcode/TwoSum.java":
                return _github_response(
                    200,
                    [{"commit": {"committer": {"date": "2026-12-06T12:00:00Z"}}}],
                )
            return _github_response(404)

        get_mock.side_effect = fake_get

        result = github_service.list_repository_files(
            "octocat", "DSA", "main", "ghp_token"
        )

        self.assertEqual(
            [item["name"] for item in result], ["Leetcode/TwoSum.java", "Main.java"]
        )
        self.assertEqual(result[0]["last_modified"], "2026-12-06T12:00:00Z")

    @patch("services.github_service.requests.get")
    def test_get_file_content_supports_leetcode_folder_path(self, get_mock):
        get_mock.return_value = _github_response(
            200,
            {
                "content": "cHVibGljIGNsYXNzIFR3b1N1bSB7fQ==\n",
                "html_url": "https://github.com/o/r/blob/main/Leetcode/TwoSum.java",
            },
        )

        result = github_service.get_repository_file_content(
            "octocat", "DSA", "main", "ghp_token", "Leetcode/TwoSum.java"
        )

        self.assertEqual(result["filename"], "Leetcode/TwoSum.java")
        self.assertEqual(result["content"], "public class TwoSum {}")
        get_mock.assert_called_once_with(
            "https://api.github.com/repos/octocat/DSA/contents/Leetcode/TwoSum.java",
            headers=ANY,
            params={"ref": "main"},
            timeout=10,
        )


if __name__ == "__main__":
    unittest.main()
