# Java Practice Lab - Backend

Local FastAPI backend service for uploading Java source files to GitHub.

## Virtual Environment Setup

### 1. Create a Virtual Environment (if not already created)
From the `backend/` directory:
```powershell
python -m venv venv
```

### 2. Activate the Virtual Environment
- **Windows PowerShell:**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
  *(If script execution is disabled on your system, run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

- **Windows Command Prompt (cmd):**
  ```cmd
  venv\Scripts\activate.bat
  ```

- **Linux / macOS:**
  ```bash
  source venv/bin/activate
  ```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

## Running the Backend

Run the server with Uvicorn (hot-reload enabled on port 8000):
```powershell
uvicorn main:app --reload --port 8000
```

Once running:
- Health check: [http://localhost:8000/health](http://localhost:8000/health)
- Interactive API Docs (Swagger UI): [http://localhost:8000/docs](http://localhost:8000/docs)
- Alternative API Docs (ReDoc): [http://localhost:8000/redoc](http://localhost:8000/redoc)

## GitHub Settings

`GET /settings` returns the configured repository and a masked token. Configure
or update settings with `POST /settings`. When updating, send an empty `token`
to keep the currently saved token. The token is stored locally in
`backend/data/settings.json`, which is excluded from Git; protect this file and
do not share it.

The following examples use Windows Command Prompt (`cmd.exe`); replace the
username, repository, branch, and token placeholders:

```cmd
curl.exe http://localhost:8000/settings
```

```cmd
curl.exe -X POST http://localhost:8000/settings -H "Content-Type: application/json" --data-raw "{\"username\":\"YOUR_GITHUB_USERNAME\",\"repo\":\"YOUR_REPOSITORY\",\"branch\":\"main\",\"token\":\"github_pat_YOUR_TOKEN\"}"
```

```cmd
curl.exe -X POST http://localhost:8000/settings -H "Content-Type: application/json" --data-raw "{\"username\":\"YOUR_GITHUB_USERNAME\",\"repo\":\"YOUR_REPOSITORY\",\"branch\":\"main\",\"token\":\"\"}"
```

To create a fine-grained token, open GitHub **Settings → Developer settings →
Personal access tokens → Fine-grained tokens → Generate new token**. Choose the
resource owner and restrict repository access to the repository you are
configuring. Under **Repository permissions**, set **Contents** to **Read and
write**, then generate and copy the token. GitHub requires Metadata read access
for repository selection; it is granted automatically. Treat the token like a
password.

## Uploading Java Code to GitHub

`POST /upload` creates or updates one `.java` source file in the configured
repository's root using the requested filename. These Windows
Command Prompt examples assume settings are configured and `Main.java` does
not yet exist for the create request:

```cmd
curl.exe -X POST http://localhost:8000/upload -H "Content-Type: application/json" --data-raw "{\"code\":\"public class Main { public static void main(String[] args) { System.out.println(42); } }\",\"filename\":\"Main.java\",\"commit_message\":\"Add Main.java\",\"overwrite\":false}"
```

Repeat with overwrite disabled to get a `409` response with the existing
filename:

```cmd
curl.exe -X POST http://localhost:8000/upload -H "Content-Type: application/json" --data-raw "{\"code\":\"public class Main { public static void main(String[] args) { System.out.println(42); } }\",\"filename\":\"Main.java\",\"commit_message\":\"Add Main.java\",\"overwrite\":false}"
```

Confirm the overwrite by setting `overwrite` to `true`:

```cmd
curl.exe -X POST http://localhost:8000/upload -H "Content-Type: application/json" --data-raw "{\"code\":\"public class Main { public static void main(String[] args) { System.out.println(42); } }\",\"filename\":\"Main.java\",\"commit_message\":\"Update Main.java\",\"overwrite\":true}"
```

## Listing and Deleting Repository Files

`GET /files` lists regular files at the configured repository's root.
`DELETE /files` requires a filename and commit message; GitHub records a
successful deletion as a commit.

```cmd
curl.exe http://localhost:8000/files
```

```cmd
curl.exe -X DELETE http://localhost:8000/files -H "Content-Type: application/json" --data-raw "{\"filename\":\"Main.java\",\"commit_message\":\"Delete file: Main.java\"}"
```
