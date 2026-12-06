import base64
import json
import unittest
from unittest.mock import ANY, Mock, patch

from fastapi import HTTPException

from routers import upload as upload_router
from routers.upload import UploadRequest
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


class UploadRouteTests(unittest.TestCase):
    @patch("routers.upload.load_settings", return_value=None)
    def test_unconfigured_returns_http_400(self, _load):
        with self.assertRaises(HTTPException) as raised:
            upload_router.upload_code(
                UploadRequest(
                    code="class Main {}",
                    filename="Main.java",
                    commit_message="Add Main",
                )
            )

        self.assertEqual(raised.exception.status_code, 400)
        self.assertIn("not configured", raised.exception.detail)

    @patch("routers.upload.load_settings", return_value=_SETTINGS)
    def test_empty_code_and_commit_message_are_rejected(self, _load):
        with self.assertRaises(HTTPException) as empty_code:
            upload_router.upload_code(
                UploadRequest(
                    code="  ",
                    filename="Main.java",
                    commit_message="Add Main",
                )
            )
        self.assertEqual(empty_code.exception.status_code, 400)
        self.assertIn("code", empty_code.exception.detail)

        with self.assertRaises(HTTPException) as empty_message:
            upload_router.upload_code(
                UploadRequest(
                    code="class Main {}",
                    filename="Main.java",
                    commit_message="  ",
                )
            )
        self.assertEqual(empty_message.exception.status_code, 400)
        self.assertIn("Commit message", empty_message.exception.detail)

    @patch("routers.upload.upload_java_file")
    @patch("routers.upload.load_settings", return_value=_SETTINGS)
    def test_existing_file_returns_exact_conflict_response(
        self, _load, upload_mock
    ):
        upload_mock.side_effect = github_service.GitHubFileExistsError("Main.java")

        response = upload_router.upload_code(
            UploadRequest(
                code="public class Main {}",
                filename="Main.java",
                commit_message="Add Main",
            )
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            json.loads(response.body), {"exists": True, "filename": "Main.java"}
        )

    @patch("routers.upload.upload_java_file")
    @patch("routers.upload.load_settings", return_value=_SETTINGS)
    def test_success_response_contains_upload_result(self, _load, upload_mock):
        upload_mock.return_value = {
            "filename": "CustomName.java",
            "action": "created",
            "commit_url": "https://github.com/octocat/hello-world/commit/abc",
            "file_url": "https://github.com/octocat/hello-world/blob/main/CustomName.java",
        }

        result = upload_router.upload_code(
            UploadRequest(
                code="public class Main {}",
                filename="  CustomName.java  ",
                commit_message="  Add Main  ",
                overwrite=False,
            )
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["filename"], "CustomName.java")
        upload_mock.assert_called_once_with(
            username="octocat",
            repo="hello-world",
            branch="main",
            token="ghp_exampletoken1234",
            code="public class Main {}",
            filename="CustomName.java",
            commit_message="Add Main",
            overwrite=False,
            folder="",
        )

    @patch("routers.upload.load_settings", return_value=_SETTINGS)
    def test_invalid_filename_returns_http_400(self, _load):
        with self.assertRaises(HTTPException) as raised:
            upload_router.upload_code(
                UploadRequest(
                    code="public class Main {}",
                    filename="../Main.java",
                    commit_message="Add",
                )
            )

        self.assertEqual(raised.exception.status_code, 400)
        self.assertIn("valid Java filename", raised.exception.detail)


class GitHubUploadTests(unittest.TestCase):
    @patch("services.github_service.requests.put")
    @patch("services.github_service.requests.get")
    def test_create_sends_only_java_content_without_sha(self, get_mock, put_mock):
        code = 'public class Main { public static void main(String[] args) { System.out.println("hi"); } }'
        get_mock.return_value = _github_response(404)
        put_mock.return_value = _github_response(
            201,
            {
                "commit": {"html_url": "https://github.com/o/r/commit/abc"},
                "content": {"html_url": "https://github.com/o/r/blob/main/Main.java"},
            },
        )

        result = github_service.upload_java_file(
            "octocat",
            "hello-world",
            "main",
            "ghp_token",
            code,
            "CustomName.java",
            "Add Main",
        )

        self.assertEqual(result["filename"], "CustomName.java")
        self.assertEqual(result["action"], "created")
        get_mock.assert_called_once_with(
            "https://api.github.com/repos/octocat/hello-world/contents/CustomName.java",
            headers=ANY,
            params={"ref": "main"},
            timeout=10,
        )
        put_args = put_mock.call_args
        self.assertEqual(
            put_args.args[0],
            "https://api.github.com/repos/octocat/hello-world/contents/CustomName.java",
        )
        self.assertEqual(
            put_args.kwargs["json"],
            {
                "message": "Add Main",
                "content": base64.b64encode(code.encode("utf-8")).decode("ascii"),
                "branch": "main",
            },
        )
        self.assertNotIn("sha", put_args.kwargs["json"])

    @patch("services.github_service.requests.put")
    @patch("services.github_service.requests.get")
    def test_overwrite_sends_existing_sha(self, get_mock, put_mock):
        code = "public class Main {}"
        get_mock.return_value = _github_response(200, {"sha": "file-sha"})
        put_mock.return_value = _github_response(
            200,
            {
                "commit": {"html_url": "https://github.com/o/r/commit/def"},
                "content": {"html_url": "https://github.com/o/r/blob/main/Main.java"},
            },
        )

        result = github_service.upload_java_file(
            "octocat",
            "hello-world",
            "main",
            "ghp_token",
            code,
            "Main.java",
            "Update Main",
            overwrite=True,
        )

        self.assertEqual(result["action"], "updated")
        self.assertEqual(put_mock.call_args.kwargs["json"]["sha"], "file-sha")

    @patch("services.github_service.requests.put")
    @patch("services.github_service.requests.get")
    def test_existing_file_without_overwrite_does_not_put(self, get_mock, put_mock):
        get_mock.return_value = _github_response(200, {"sha": "file-sha"})

        with self.assertRaises(github_service.GitHubFileExistsError) as raised:
            github_service.upload_java_file(
                "octocat",
                "hello-world",
                "main",
                "ghp_token",
                "public class Main {}",
                "Main.java",
                "Add Main",
            )

        self.assertEqual(raised.exception.filename, "Main.java")
        put_mock.assert_not_called()

    @patch("services.github_service.requests.put")
    @patch("services.github_service.requests.get")
    def test_put_422_maps_to_clear_upload_error(self, get_mock, put_mock):
        get_mock.return_value = _github_response(404)
        put_mock.return_value = _github_response(422)

        with self.assertRaises(github_service.GitHubUploadError) as raised:
            github_service.upload_java_file(
                "octocat",
                "hello-world",
                "main",
                "ghp_token",
                "public class Main {}",
                "Main.java",
                "Add Main",
            )

        self.assertEqual(raised.exception.status_code, 422)
        self.assertIn("rejected the upload", str(raised.exception))

    @patch("services.github_service.requests.put")
    @patch("services.github_service.requests.get")
    def test_upload_to_folder_uses_folder_prefix_in_github_path(
        self, get_mock, put_mock
    ):
        code = "public class TwoSum {}"
        get_mock.return_value = _github_response(404)
        put_mock.return_value = _github_response(
            201,
            {
                "commit": {"html_url": "https://github.com/o/r/commit/abc"},
                "content": {
                    "html_url": "https://github.com/o/r/blob/main/Leetcode/TwoSum.java"
                },
            },
        )

        result = github_service.upload_java_file(
            "octocat",
            "DSA",
            "main",
            "ghp_token",
            code,
            "TwoSum.java",
            "Add TwoSum",
            folder="Leetcode",
        )

        self.assertEqual(result["filename"], "Leetcode/TwoSum.java")
        get_mock.assert_called_once_with(
            "https://api.github.com/repos/octocat/DSA/contents/Leetcode/TwoSum.java",
            headers=ANY,
            params={"ref": "main"},
            timeout=10,
        )
        self.assertEqual(
            put_mock.call_args.args[0],
            "https://api.github.com/repos/octocat/DSA/contents/Leetcode/TwoSum.java",
        )

    def test_invalid_folder_is_rejected(self):
        with self.assertRaises(ValueError):
            github_service.upload_java_file(
                "octocat",
                "DSA",
                "main",
                "ghp_token",
                "public class Main {}",
                "Main.java",
                "Add Main",
                folder="../bad",
            )


if __name__ == "__main__":
    unittest.main()
